"""Tests for PDF/DOCX extraction, security validation, and OCR fallback handling."""

from pathlib import Path
import fitz
import pytest

from app.services.resume_extractor import (
    DocumentExtractionError,
    extract_docx_text,
    extract_pdf_text,
    sanitize_filename,
    save_and_extract_document,
    validate_upload,
)


SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"


def test_sanitize_filename_blocks_path_traversal():
    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert sanitize_filename("my resume (final)!.docx") == "my_resume__final__.docx"


def test_validate_upload_rejects_unsupported_and_corrupted():
    with pytest.raises(DocumentExtractionError) as exc:
        validate_upload("malware.exe", b"MZ123456")
    assert exc.value.code == "UNSUPPORTED_FILE_FORMAT"

    with pytest.raises(DocumentExtractionError) as exc2:
        validate_upload("fake.pdf", b"not really a pdf")
    assert exc2.value.code == "INVALID_PDF_SIGNATURE"

    with pytest.raises(DocumentExtractionError) as exc3:
        validate_upload("empty.pdf", b"")
    assert exc3.value.code == "EMPTY_FILE"


def test_extract_sample_pdf_and_docx_succeeds(isolated_env):
    pdf_bytes = (SAMPLE_DIR / "sample_resume_data_science.pdf").read_bytes()
    doc_res = save_and_extract_document("sample_resume_data_science.pdf", pdf_bytes, "sess-1")
    assert doc_res.file_type == "pdf"
    assert doc_res.page_count >= 1
    assert not doc_res.used_ocr
    assert "Flight Price Prediction System" in doc_res.text
    assert Path(doc_res.stored_filepath).exists()

    docx_bytes = (SAMPLE_DIR / "sample_resume_fullstack.docx").read_bytes()
    docx_res = save_and_extract_document("sample_resume_fullstack.docx", docx_bytes, "sess-2")
    assert docx_res.file_type == "docx"
    assert "TaskFlow Kanban Workspace" in docx_res.text


def test_multipage_pdf_extraction():
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((50, 72), "Aarav Sharma\nPython Machine Learning Engineer with experience in FastAPI and SQL.")
    p2 = doc.new_page()
    p2.insert_text((50, 72), "Projects:\nFlight Price Prediction using Scikit-learn, Pandas, NumPy, and Random Forest.")
    pdf_bytes = doc.tobytes()
    doc.close()

    text, pages, method, used_ocr = extract_pdf_text(pdf_bytes)
    assert pages == 2
    assert method == "pymupdf_text"
    assert used_ocr is False
    assert "Flight Price Prediction" in text


def test_scanned_pdf_without_text_triggers_ocr_or_clean_error():
    # Create an image-only PDF (blank drawing, no text layer)
    doc = fitz.open()
    page = doc.new_page()
    page.draw_rect(fitz.Rect(50, 50, 200, 100), color=(0, 0, 0))
    pdf_bytes = doc.tobytes()
    doc.close()

    with pytest.raises(DocumentExtractionError) as exc:
        extract_pdf_text(pdf_bytes)
    assert exc.value.code in {"SCANNED_PDF_OCR_UNAVAILABLE", "UNREADABLE_RESUME_TEXT"}
