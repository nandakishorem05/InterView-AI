"""Generate realistic fictional sample PDF/DOCX resumes and Job Descriptions for testing."""

from pathlib import Path
import fitz  # PyMuPDF
from docx import Document


SAMPLE_DS_RESUME = """Aarav Sharma
Junior Data Scientist | Python & Machine Learning Enthusiast
Email: aarav.sharma.fictional@example.com | Location: Bengaluru, India

EDUCATION
B.Sc. / BCA in Computer Science & Data Analytics — National Institute of Computing (2022 - 2025)
CGPA: 8.6 / 10

INTERNSHIP EXPERIENCE
Data Science Intern — FinMetrics Analytics Pvt. Ltd. (Jan 2025 - May 2025, 5 months)
- Built automated exploratory data analysis notebooks using Python, Pandas, and Matplotlib.
- Cleaned customer churn datasets with 120,000+ rows and improved missing-value imputation pipelines.

PROJECTS
1. Flight Price Prediction System
Technologies: Python, Pandas, NumPy, Scikit-learn, Machine Learning, Streamlit
- Solved the problem of fluctuating domestic airline ticket prices by predicting fare ranges prior to booking.
- Engineered temporal features (journey day, month, departure hour, duration) and handled categorical variables such as Airline, Source, and Destination using One-Hot Encoding.
- Trained and compared Linear Regression, Decision Tree, and Random Forest Regressor models, achieving R2 = 0.84 with Random Forest.

2. Local Document Q&A Chatbot using RAG
Technologies: Python, LangChain, RAG, Sentence Transformers, ChromaDB, Ollama
- Built a Retrieval-Augmented Generation assistant to answer questions over college study notes without external APIs.
- Split PDF documents into 500-character overlapping chunks, generated dense embeddings, and retrieved top-4 relevant chunks for local LLM synthesis.

TECHNICAL SKILLS
Python, SQL, Pandas, NumPy, Scikit-learn, Machine Learning, Data Visualization, Matplotlib, Git, RAG, Ollama

SOFT SKILLS
Analytical thinking, clear communication, teamwork, curiosity

CERTIFICATIONS
- Google Data Analytics Certificate (Coursera)
- Machine Learning Foundations (NPTEL)
"""

SAMPLE_FS_RESUME = """Priya Nair
Full-Stack Web Developer (React & FastAPI)
Email: priya.nair.fictional@example.com | Location: Pune, India

EDUCATION
Bachelor of Computer Applications (BCA) — Savitribai Phule Pune University (2021 - 2024)

WORK EXPERIENCE
Junior Software Developer — CloudCraft Solutions (Jul 2024 - Present, 10 months)
- Developed REST APIs in FastAPI and PostgreSQL for internal inventory tracking.
- Built responsive React + Tailwind CSS dashboard modules with JWT authentication.

PROJECTS
1. TaskFlow Kanban Workspace
Technologies: React, Vite, Tailwind CSS, FastAPI, SQLite, SQLAlchemy, Docker
- Designed a real-time project board with drag-and-drop task columns and role-based permissions.
- Added automated Pytest API integration tests covering 92% of backend endpoints.

TECHNICAL SKILLS
JavaScript, TypeScript, React, Tailwind CSS, Python, FastAPI, SQL, SQLite, PostgreSQL, Git, Docker, Pytest
"""

SAMPLE_DS_JD = """Job Title: Junior Data Scientist
Company: Horizon AI Labs (Fictional)
Experience Requirements: 0-2 years (internships and strong ML projects welcome)
Education Requirements: Bachelor's degree in Computer Science, BCA, Data Science, or related field.

Responsibilities:
- Build, evaluate, and iterate on supervised machine learning models for pricing and forecasting.
- Clean, preprocess, and engineer features from structured tabular and text datasets.
- Collaborate with product engineers to deploy models behind clean Python APIs.
- Communicate model limitations, evaluation metrics, and trade-offs clearly to stakeholders.

Required Skills:
Python, Pandas, NumPy, Scikit-learn, Machine Learning, SQL, Statistics, Git

Preferred Skills:
RAG, LLM, FastAPI, Docker, Feature Engineering, Cross-validation

Tools and Technologies:
Python, Jupyter, Scikit-learn, SQLite/PostgreSQL, Ollama or Hugging Face Transformers
"""

SAMPLE_FS_JD = """Job Title: Junior Full-Stack Developer
Experience Requirements: 0-1.5 years
Required Skills: React, JavaScript, Tailwind CSS, Python, FastAPI, SQL, REST API, Git
Preferred Skills: TypeScript, Docker, Pytest, PostgreSQL
Responsibilities:
- Build responsive frontend interfaces in React and Tailwind CSS.
- Design maintainable backend REST APIs using Python and FastAPI.
- Write unit and integration tests to ensure reliability.
"""


def write_pdf(path: Path, text: str) -> None:
    doc = fitz.open()
    page = doc.new_page()
    margin = 48
    rect = fitz.Rect(margin, margin, page.rect.width - margin, page.rect.height - margin)
    page.insert_textbox(rect, text, fontsize=10.5, fontname="helv")
    doc.save(str(path))
    doc.close()


def write_docx(path: Path, text: str) -> None:
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(str(path))


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "tests" / "sample_data"
    out_dir.mkdir(parents=True, exist_ok=True)

    write_pdf(out_dir / "sample_resume_data_science.pdf", SAMPLE_DS_RESUME)
    write_docx(out_dir / "sample_resume_fullstack.docx", SAMPLE_FS_RESUME)
    write_pdf(out_dir / "sample_jd_data_scientist.pdf", SAMPLE_DS_JD)
    (out_dir / "sample_jd_data_scientist.txt").write_text(SAMPLE_DS_JD, encoding="utf-8")
    (out_dir / "sample_jd_fullstack.txt").write_text(SAMPLE_FS_JD, encoding="utf-8")
    print(f"Sample test documents generated in: {out_dir}")


if __name__ == "__main__":
    main()
