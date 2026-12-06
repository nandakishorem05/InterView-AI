"""Resume and document text extraction with PDF, DOCX, validation, and OCR fallback."""

from __future__ import annotations

import io
import os
import re
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import fitz  # PyMuPDF
import pytesseract
from docx import Document
from PIL import Image

from app.config import settings


ALLOWED_EXTENSIONS = {".pdf", ".docx"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
JD_ALLOWED_EXTENSIONS = ALLOWED_EXTENSIONS | IMAGE_EXTENSIONS
PDF_MAGIC = b"%PDF"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX is an OpenXML ZIP container


class DocumentExtractionError(Exception):
    """Raised when uploaded document validation or text extraction fails."""

    def __init__(self, code: str, message: str, recovery_steps=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.recovery_steps = recovery_steps or []


@dataclass
class ExtractedDocument:
    original_filename: str
    stored_filepath: str
    file_type: str
    file_size_bytes: int
    page_count: int
    extraction_method: str
    used_ocr: bool
    text: str


def sanitize_filename(filename: str) -> str:
    """Strip directory traversal and unsafe characters from user-supplied filenames."""
    base = Path(filename or "upload").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:120] or "document"


def validate_upload(filename: str, content: bytes, allow_images: bool = False) -> Tuple[str, str]:
    """Validate extension, file size, non-empty payload, and magic bytes."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    allowed = JD_ALLOWED_EXTENSIONS if allow_images else ALLOWED_EXTENSIONS
    if ext not in allowed:
        allowed_label = "PDF, DOCX, PNG, JPG, or WEBP" if allow_images else "PDF and DOCX"
        raise DocumentExtractionError(
            code="UNSUPPORTED_FILE_FORMAT",
            message=f"Unsupported file type '{ext or 'unknown'}'. Only {allowed_label} files are allowed.",
            recovery_steps=[f"Upload a valid {allowed_label} file and try again."],
        )

    if not content:
        raise DocumentExtractionError(
            code="EMPTY_FILE",
            message="The uploaded file is empty (0 bytes).",
            recovery_steps=["Verify the file on disk and re-upload."],
        )

    if len(content) > settings.max_upload_size_bytes:
        raise DocumentExtractionError(
            code="FILE_TOO_LARGE",
            message=f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
            recovery_steps=["Compress the file or remove large embedded images and retry."],
        )

    if ext == ".pdf" and not content.lstrip()[:8].startswith(PDF_MAGIC):
        raise DocumentExtractionError(
            code="INVALID_PDF_SIGNATURE",
            message="The file extension is .pdf, but its binary header is not a valid PDF document.",
            recovery_steps=["Re-export the file as a genuine PDF and try again."],
        )

    if ext == ".docx" and not content[:4].startswith(ZIP_MAGIC):
        raise DocumentExtractionError(
            code="INVALID_DOCX_SIGNATURE",
            message="The file extension is .docx, but its binary structure is not a valid Word document.",
            recovery_steps=["Save the file as .docx (not legacy .doc) in Word or LibreOffice."],
        )

    if ext in IMAGE_EXTENSIONS:
        try:
            with Image.open(io.BytesIO(content)) as img:
                img.verify()
        except Exception as exc:
            raise DocumentExtractionError(
                code="INVALID_IMAGE_FILE",
                message="The uploaded image could not be opened or appears corrupted.",
                recovery_steps=["Upload a valid PNG, JPG, or WEBP screenshot of the job description."],
            ) from exc

    return safe_name, ext.lstrip(".")


def _configure_tesseract() -> bool:
    """Locate Tesseract OCR binary on Windows/PATH and configure pytesseract."""
    if settings.tesseract_cmd and Path(settings.tesseract_cmd).exists():
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        return True

    in_path = shutil.which("tesseract")
    if in_path:
        pytesseract.pytesseract.tesseract_cmd = in_path
        return True

    common_windows_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    for candidate in common_windows_paths:
        if Path(candidate).exists():
            pytesseract.pytesseract.tesseract_cmd = candidate
            return True
    return False


def _clean_text(text: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    collapsed = "\n".join(ln for ln in lines if ln)
    return collapsed.strip()


def _is_text_readable(text: str) -> bool:
    """Check whether extracted text contains meaningful readable words."""
    alpha_chars = len(re.findall(r"[A-Za-z0-9]", text))
    words = re.findall(r"[A-Za-z]{2,}", text)
    return alpha_chars >= 60 and len(words) >= 12


def _extract_pdf_with_ocr(doc: fitz.Document) -> str:
    if not _configure_tesseract():
        raise DocumentExtractionError(
            code="SCANNED_PDF_OCR_UNAVAILABLE",
            message=(
                "This PDF appears to be scanned or image-based (no selectable text found), "
                "and Tesseract OCR is not installed on this computer."
            ),
            recovery_steps=[
                "Install free Tesseract OCR for Windows (e.g. UB-Mannheim Tesseract installer).",
                "Or export a text-searchable PDF / DOCX version of your resume and upload again.",
            ],
        )

    ocr_pages = []
    for page_index in range(len(doc)):
        page = doc[page_index]
        # Render at 220 DPI for crisp OCR accuracy without excessive RAM
        pix = page.get_pixmap(dpi=220)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        page_text = pytesseract.image_to_string(img)
        if page_text.strip():
            ocr_pages.append(page_text)
    return _clean_text("\n\n".join(ocr_pages))


def extract_pdf_text(content: bytes) -> Tuple[str, int, str, bool]:
    """Extract text from multi-page PDF, falling back to Tesseract OCR if scanned."""
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentExtractionError(
            code="CORRUPTED_PDF",
            message="Unable to open the PDF file. It may be corrupted or password-protected.",
            recovery_steps=["Ensure the PDF is not password-protected and opens normally, then re-upload."],
        ) from exc

    try:
        if doc.needs_pass:
            raise DocumentExtractionError(
                code="ENCRYPTED_PDF",
                message="The uploaded PDF is password-protected and cannot be read.",
                recovery_steps=["Remove password protection from the PDF and re-upload."],
            )

        page_count = len(doc)
        if page_count == 0:
            raise DocumentExtractionError(
                code="EMPTY_PDF",
                message="The PDF contains 0 pages.",
                recovery_steps=["Upload a valid non-empty resume PDF."],
            )

        pages_text = [doc[i].get_text("text") for i in range(page_count)]
        combined = _clean_text("\n\n".join(pages_text))

        if _is_text_readable(combined):
            return combined, page_count, "pymupdf_text", False

        # Fallback to OCR for scanned PDFs
        ocr_text = _extract_pdf_with_ocr(doc)
        if _is_text_readable(ocr_text):
            return ocr_text, page_count, "tesseract_ocr", True

        raise DocumentExtractionError(
            code="UNREADABLE_RESUME_TEXT",
            message="No readable text could be extracted from the PDF, even after OCR.",
            recovery_steps=[
                "Verify the PDF contains legible text (not blank or heavily distorted images).",
                "Try uploading a text-based PDF or DOCX file.",
            ],
        )
    finally:
        doc.close()


def extract_docx_text(content: bytes) -> Tuple[str, int, str, bool]:
    """Extract paragraphs and table cells from a DOCX file."""
    try:
        doc = Document(io.BytesIO(content))
    except Exception as exc:
        raise DocumentExtractionError(
            code="CORRUPTED_DOCX",
            message="Unable to read the DOCX file. It may be corrupted.",
            recovery_steps=["Open and re-save the document in Word or LibreOffice as .docx."],
        ) from exc

    chunks = []
    for para in doc.paragraphs:
        if para.text.strip():
            chunks.append(para.text.strip())

    for table in doc.tables:
        for row in table.rows:
            row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_vals:
                chunks.append(" | ".join(dict.fromkeys(row_vals)))

    combined = _clean_text("\n".join(chunks))
    if not _is_text_readable(combined):
        raise DocumentExtractionError(
            code="EMPTY_DOCX_CONTENT",
            message="The DOCX document does not contain enough readable text.",
            recovery_steps=["Ensure your resume content is written as text rather than embedded screenshots."],
        )

    # Approximate page count for DOCX based on word density (~450 words/page)
    word_count = len(combined.split())
    approx_pages = max(1, (word_count + 449) // 450)
    return combined, approx_pages, "python_docx", False


def extract_image_text(content: bytes) -> str:
    """Extract text from an uploaded JD image using local Tesseract OCR if available."""
    if not _configure_tesseract():
        raise DocumentExtractionError(
            code="IMAGE_OCR_UNAVAILABLE",
            message="Local Tesseract OCR is not installed.",
        )
    img = Image.open(io.BytesIO(content))
    return _clean_text(pytesseract.image_to_string(img))


def store_validated_file(safe_name: str, content: bytes, session_id: str) -> str:
    """Store validated upload locally inside upload_dir with path-traversal guard."""
    upload_root = Path(settings.upload_dir)
    upload_root.mkdir(parents=True, exist_ok=True)
    stored_name = f"{session_id}_{uuid.uuid4().hex[:8]}_{safe_name}"
    stored_path = (upload_root / stored_name).resolve()

    if upload_root.resolve() not in stored_path.parents:
        raise DocumentExtractionError(
            code="UNSAFE_FILEPATH",
            message="Unsafe file path detected during upload storage.",
        )

    stored_path.write_bytes(content)
    return str(stored_path)


def save_and_extract_document(filename: str, content: bytes, session_id: str) -> ExtractedDocument:
    """Validate, securely store locally, and extract readable text from PDF or DOCX."""
    safe_name, file_type = validate_upload(filename, content, allow_images=False)

    if file_type == "pdf":
        text, page_count, method, used_ocr = extract_pdf_text(content)
    else:
        text, page_count, method, used_ocr = extract_docx_text(content)

    stored_path = store_validated_file(safe_name, content, session_id)

    return ExtractedDocument(
        original_filename=safe_name,
        stored_filepath=stored_path,
        file_type=file_type,
        file_size_bytes=len(content),
        page_count=page_count,
        extraction_method=method,
        used_ocr=used_ocr,
        text=text,
    )
