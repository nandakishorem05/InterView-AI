# INTERVIEWMATE AI
> **Your Personal AI Interview Coach** — A 100% free, local-first, privacy-preserving AI Interview Simulator powered by Ollama, FastAPI, React, SQLite, and ReportLab.

---

## Key Features
- **Zero Paid APIs**: Runs completely locally on Windows 11 using open-source Ollama models (`qwen2.5:3b`, `llama3.2:3b`, `qwen2.5:7b`, etc.). No OpenAI, Gemini, or cloud keys needed.
- **Multi-Format Resume & JD Ingestion**: Supports PDF & DOCX resumes (multi-page + Tesseract OCR fallback for scanned PDFs) and pasted or uploaded Job Descriptions.
- **Deep Project & Compatibility Analysis**: Extracts projects, technologies, implementation details, skill overlap, and missing/probe areas without fabricating experience.
- **Human-Like Conversational Interviewer**: Greets naturally, asks one question at a time, maintains stateful conversation memory, asks intelligent follow-ups on brief/vague answers, challenges technical inaccuracies politely, adapts difficulty dynamically, and ends gracefully.
- **Optional Local Voice Mode**: Uses free browser Web Speech API (`SpeechSynthesis` + `SpeechRecognition` + `MediaRecorder`) with optional offline `faster-whisper` backend STT. Text mode is always available.
- **Detailed Scorecard & PDF Export**: Scores 6 competency dimensions (/100) + overall score, provides question-by-question feedback, stronger example answers, study roadmap, and downloadable ReportLab PDF.
- **Complete Technical Guide PDF**: Included in `documentation/INTERVIEWMATE_AI_COMPLETE_TECHNICAL_GUIDE.pdf`.

---

## System Requirements (Windows 11)
- **Python**: 3.11+ (tested on Python 3.13)
- **Node.js**: 18+ (tested on Node 22)
- **Ollama**: Free local LLM runtime ([https://ollama.com/download](https://ollama.com/download))
- **RAM**: 8 GB minimum (for `qwen2.5:3b` ~1.9 GB), 16 GB recommended for `qwen2.5:7b`
- **Optional**:
  - **Tesseract OCR** (only for scanned image-only PDFs)
  - **`faster-whisper`** (`pip install faster-whisper`, only for offline Whisper voice transcription)

---

## Quick Start (Windows 11)

### 1. Automated Setup
Double-click `scripts\setup_windows.bat` or run in PowerShell:
```powershell
.\scripts\setup_windows.ps1
```

### 2. Download Local AI Model (if not already pulled)
```powershell
ollama pull qwen2.5:3b
ollama serve
```

### 3. Start Backend & Frontend
In two terminals (or double-click the `.bat` files in `scripts/`):
- **Backend** (`http://127.0.0.1:8000`):
  ```cmd
  scripts\start_backend.bat
  ```
- **Frontend** (`http://localhost:5173`):
  ```cmd
  scripts\start_frontend.bat
  ```

Open **http://localhost:5173** in Microsoft Edge or Google Chrome.

---

## Running Tests
```powershell
python -m pytest INTERVIEWMATE_AI/tests -v
```
Frontend unit tests:
```powershell
cd INTERVIEWMATE_AI/frontend
npm test
```

---

## Open-Source Licences
All core dependencies use permissive open-source licences (MIT, Apache-2.0, BSD-3-Clause, LGPL-compatible). See `documentation/INTERVIEWMATE_AI_COMPLETE_TECHNICAL_GUIDE.pdf` for the complete dependency & licence breakdown.
