import fitz
import json
from io import BytesIO
from types import SimpleNamespace
from fastapi.testclient import TestClient

from app import main as main_module
from app.main import app


def test_core_flow(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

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


def test_gemini_draft_uses_server_key_and_omits_candidate_name(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    profile = SimpleNamespace(
        name="Private Candidate Name",
        education="MCA",
        skills="Python, SQL",
        experience="Built a FastAPI project",
        interests="AI startups",
        resume_text="PRIVATE RESUME TEXT MUST NOT BE SENT",
    )
    startup = SimpleNamespace(
        name="Example SaaS",
        sector="SaaS",
        description="A software platform for small businesses",
    )
    founder = SimpleNamespace(
        name="Asha Founder",
        role="Co-founder",
        startup=startup,
    )
    model_text = json.dumps({
        "subject": "Exploring opportunities at Example SaaS",
        "body": "Hi Asha,\n\nI have experience with Python and SQL and would value learning about your SaaS work.\n\nBest,\n[Candidate]",
    })
    response_body = json.dumps({
        "candidates": [{"content": {"parts": [{"text": model_text}]}}]
    }).encode("utf-8")
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["key_header"] = request.get_header("X-goog-api-key")
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return BytesIO(response_body)

    monkeypatch.setattr(main_module.urllib.request, "urlopen", fake_urlopen)
    result = main_module._gemini_email(profile, founder)

    assert result is not None
    assert result["generation_mode"] == "gemini:gemini-3.1-flash-lite"
    assert "Private Candidate Name" not in json.dumps(captured["payload"])
    assert "PRIVATE RESUME TEXT MUST NOT BE SENT" not in json.dumps(captured["payload"])
    assert captured["key_header"] == "unit-test-key"
    assert result["body"].endswith("Best,\nPrivate Candidate Name")
