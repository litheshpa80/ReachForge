import fitz
from fastapi.testclient import TestClient

from app.main import app


def test_core_flow(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200

        stats = client.get("/api/dashboard").json()
        startups = client.get("/api/startups").json()
        founders = client.get("/api/founders").json()

        assert stats["startups"] == 12
        assert stats["founders"] == 29
        assert len(startups) == 12
        assert len(founders) == 29
        assert all(founder["email"] is None for founder in founders)

        profile = client.post("/api/profile", json={
            "name": "Demo Candidate",
            "education": "MCA",
            "skills": "Python SQL",
            "experience": "Built a FastAPI project",
            "interests": "AI startups",
        })
        assert profile.status_code == 200

        # Create a small text-based PDF and check the extraction route.
        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text((72, 72), "Demo Candidate — Python, SQL and FastAPI")
        pdf_bytes = pdf.tobytes()
        pdf.close()

        resume = client.post(
            "/api/profile/resume",
            files={"file": ("sample-resume.pdf", pdf_bytes, "application/pdf")},
        )
        assert resume.status_code == 200
        assert "Python" in resume.json()["text"]

        founder = founders[0]
        generated = client.post(f"/api/emails/generate?founder_id={founder['id']}")
        assert generated.status_code == 200
        assert generated.json()["generation_mode"] == "local-template"

        draft = client.post("/api/emails", json={
            "founder_id": founder["id"],
            "subject": generated.json()["subject"],
            "body": generated.json()["body"],
        })
        assert draft.status_code == 200
        assert client.get("/api/emails").json()

        # This must reject a recipient other than the configured sender before SMTP is called.
        monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
        monkeypatch.setenv("SMTP_PORT", "587")
        monkeypatch.setenv("SMTP_USER", "owner@example.com")
        monkeypatch.setenv("SMTP_PASSWORD", "test-not-a-real-password")
        blocked = client.post(
            f"/api/emails/{draft.json()['id']}/test-send?recipient=founder@example.com"
        )
        assert blocked.status_code == 403
