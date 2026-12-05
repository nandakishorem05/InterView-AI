# INTERVIEWMATE AI — System Architecture

INTERVIEWMATE AI follows a **100% local, modular, privacy-first client-server architecture** designed for Windows 11 with zero paid APIs.

## High-Level Components
1. **Frontend (React 18 + Vite + Tailwind CSS + Recharts)**
   - Runs locally at `http://localhost:5173`.
   - Guides the user through Upload & JD -> Analysis & Compatibility -> Configuration & Live Interview -> Final Scorecard & PDF Download -> Session History.
   - Optional Voice Mode uses browser-native `window.speechSynthesis` (TTS), `MediaRecorder`, and `SpeechRecognition` (with optional offline `faster-whisper` backend endpoint).

2. **Backend API & Orchestration (FastAPI 0.115.0 + Uvicorn 0.30.0 + Pydantic 2.14.0)**
   - Runs locally at `http://127.0.0.1:8000`.
   - Separates concerns into dedicated services:
     - `resume_extractor.py` (PyMuPDF + python-docx + Tesseract OCR fallback)
     - `resume_parser.py` & `jd_parser.py` (regex + LLM structured extraction)
     - `compatibility_engine.py` (RapidFuzz + scikit-learn TF-IDF + LLM gap briefing)
     - `question_generator.py` & `conversation_manager.py` (blueprint + sliding window memory)
     - `interviewer_engine.py` (human-like interviewer system prompt & strict JSON output)
     - `evaluation_engine.py` (semantic rubric scoring & final report synthesis)
     - `report_generator.py` (ReportLab multi-page PDF export)

3. **Local Inference Runtime (Ollama + `qwen2.5:3b`)**
   - Runs locally at `http://127.0.0.1:11434/api/chat`.
   - Uses JSON-mode structured responses validated by Pydantic schemas with automatic retry/repair.

4. **Local Storage (SQLite + SQLAlchemy 2.1.9 + Local Filesystem)**
   - Stores sessions, parsed JSON metadata, turns, evaluations, and reports in `backend/data/interviewmate.db`.
   - Supports one-click cascade deletion of database records and physical files.
