"""End-to-end FastAPI integration tests covering the complete INTERVIEWMATE AI workflow."""

from pathlib import Path

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"


def test_full_interview_workflow_pdf_resume_to_pdf_report_and_delete(isolated_env):
    client = isolated_env["client"]
    upload_dir = isolated_env["upload_dir"]
    reports_dir = isolated_env["reports_dir"]

    # 1. Health & AI status
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["app_name"] == "INTERVIEWMATE AI"

    ai = client.get("/api/health/ai")
    assert ai.status_code == 200
    assert ai.json()["ollama_reachable"] is True

    # 2. Create session
    sess = client.post("/api/sessions")
    assert sess.status_code == 200
    session_id = sess.json()["session_id"]

    # 3. Upload PDF Resume
    pdf_bytes = (SAMPLE_DIR / "sample_resume_data_science.pdf").read_bytes()
    res_resp = client.post(
        f"/api/sessions/{session_id}/resume",
        files={"file": ("sample_resume_data_science.pdf", pdf_bytes, "application/pdf")},
    )
    assert res_resp.status_code == 200
    res_data = res_resp.json()
    assert res_data["parsed_resume"]["candidate_name"] == "Aarav Sharma"
    assert len(res_data["parsed_resume"]["projects"]) >= 2

    # 4. Submit Job Description (text)
    jd_text = (SAMPLE_DIR / "sample_jd_data_scientist.txt").read_text(encoding="utf-8")
    jd_resp = client.post(f"/api/sessions/{session_id}/jd", data={"jd_text": jd_text})
    assert jd_resp.status_code == 200
    assert jd_resp.json()["parsed_jd"]["job_title"] == "Junior Data Scientist"

    # 5. Compatibility Analysis (verify private brief is NOT leaked to public response)
    compat_resp = client.post(f"/api/sessions/{session_id}/analyze-compatibility")
    assert compat_resp.status_code == 200
    compat_data = compat_resp.json()["compatibility"]
    assert compat_data["match_percentage"] > 0
    assert "Python" in compat_data["matching_skills"]
    assert "private_interviewer_brief" not in compat_data

    # 6. Configure Interview (5 questions)
    cfg_resp = client.post(
        f"/api/sessions/{session_id}/configure",
        json={
            "interview_type": "Mixed",
            "difficulty": "Intermediate",
            "total_questions": 5,
            "duration_minutes": 15,
            "interview_style": "Professional",
        },
    )
    assert cfg_resp.status_code == 200

    # 7. Start Interview (Greeting + Q1)
    start_resp = client.post(f"/api/sessions/{session_id}/start")
    assert start_resp.status_code == 200
    state = start_resp.json()
    assert state["status"] == "in_progress"
    assert len(state["turns"]) == 1
    assert "Aarav" in state["turns"][0]["interviewer_message"]

    # 8. Submit Answer 1 -> triggers contextual follow-up
    ans1 = client.post(
        f"/api/sessions/{session_id}/answer",
        json={"answer": "I used machine learning to predict flight prices.", "answer_mode": "text"},
    )
    assert ans1.status_code == 200
    state1 = ans1.json()
    assert len(state1["turns"]) == 2
    assert state1["turns"][1]["is_follow_up"] is True

    # 9. Submit Answer 2 & Answer 3, then End Interview Early
    ans2 = client.post(
        f"/api/sessions/{session_id}/answer",
        json={
            "answer": "I chose Random Forest Regressor because it captures non-linear feature interactions.",
            "answer_mode": "text",
        },
    )
    assert ans2.status_code == 200
    assert len(ans2.json()["turns"]) == 3

    end_resp = client.post(f"/api/sessions/{session_id}/end")
    assert end_resp.status_code == 200
    assert end_resp.json()["is_completed"] is True

    # 10. Generate Report & Download PDF
    rep_resp = client.post(f"/api/sessions/{session_id}/report")
    assert rep_resp.status_code == 200
    rep = rep_resp.json()
    assert rep["overall_score"] > 0
    assert rep["questions_answered"] == 2
    assert "practice" in rep["disclaimer"].lower()

    pdf_resp = client.get(f"/api/sessions/{session_id}/report/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Verify files exist on disk before deletion
    assert any(upload_dir.iterdir())
    assert any(reports_dir.iterdir())

    # 11. List sessions & Delete session (verifies local privacy cleanup)
    list_resp = client.get("/api/sessions")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    del_resp = client.delete(f"/api/sessions/{session_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert del_resp.json()["files_removed"] >= 2
    assert list(upload_dir.iterdir()) == []
    assert list(reports_dir.iterdir()) == []


def test_docx_resume_and_pdf_jd_upload(isolated_env):
    client = isolated_env["client"]
    session_id = client.post("/api/sessions").json()["session_id"]

    docx_bytes = (SAMPLE_DIR / "sample_resume_fullstack.docx").read_bytes()
    r = client.post(
        f"/api/sessions/{session_id}/resume",
        files={
            "file": (
                "sample_resume_fullstack.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert r.status_code == 200
    assert r.json()["parsed_resume"]["candidate_name"] == "Priya Nair"

    jd_pdf_bytes = (SAMPLE_DIR / "sample_jd_data_scientist.pdf").read_bytes()
    j = client.post(
        f"/api/sessions/{session_id}/jd",
        files={"file": ("sample_jd_data_scientist.pdf", jd_pdf_bytes, "application/pdf")},
    )
    assert j.status_code == 200
    assert j.json()["source_type"] == "pdf"


def test_error_handling_endpoints(isolated_env):
    client = isolated_env["client"]
    session_id = client.post("/api/sessions").json()["session_id"]

    # Unsupported file extension
    bad_file = client.post(
        f"/api/sessions/{session_id}/resume",
        files={"file": ("resume.txt", b"hello world", "text/plain")},
    )
    assert bad_file.status_code == 400
    assert bad_file.json()["detail"]["code"] == "UNSUPPORTED_FILE_FORMAT"

    # Empty JD
    bad_jd = client.post(f"/api/sessions/{session_id}/jd", data={"jd_text": "hi"})
    assert bad_jd.status_code == 400
    assert bad_jd.json()["detail"]["code"] == "EMPTY_JOB_DESCRIPTION"

    # Voice capabilities & graceful 501 if faster-whisper absent
    v_cap = client.get("/api/voice/capabilities")
    assert v_cap.status_code == 200
    assert v_cap.json()["text_mode_always_available"] is True
