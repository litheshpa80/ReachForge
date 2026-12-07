import fitz
import json
from io import BytesIO
from types import SimpleNamespace
from uuid import UUID

from fastapi import Depends
from fastapi.testclient import TestClient

from app import main as main_module
from app.database import Base, SessionLocal, engine, get_db
from app.main import app, get_current_user
from app.models import EmailDraft, OutreachEvent, UserProfile

USER_ONE = UUID("11111111-1111-4111-8111-111111111111")
USER_TWO = UUID("22222222-2222-4222-8222-222222222222")


def auth_dependency(user_id):
    def _authenticated_user(db=Depends(get_db)):
        db.info["user_id"] = user_id
        return {"id": user_id, "email": f"{user_id}@example.test"}
    return _authenticated_user


def cleanup_user(user_id):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.query(EmailDraft).filter(EmailDraft.user_id == user_id).delete(synchronize_session=False)
        db.query(OutreachEvent).filter(OutreachEvent.user_id == user_id).delete(synchronize_session=False)
        db.query(UserProfile).filter(UserProfile.user_id == user_id).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def test_core_flow(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cleanup_user(USER_ONE)
    app.dependency_overrides[get_current_user] = auth_dependency(USER_ONE)
    try:
        with TestClient(app) as client:
            assert client.get("/api/health").status_code == 200
            stats = client.get("/api/dashboard").json()
            startups = client.get("/api/startups").json()
            founders = client.get("/api/founders").json()
            assert stats["startups"] == 12 and stats["founders"] == 29
            assert len(startups) == 12 and len(founders) == 29
            assert all(founder["email"] is None for founder in founders)

            profile = client.post("/api/profile", json={
                "name": "Demo Candidate", "education": "MCA", "skills": "Python SQL",
                "experience": "Built a FastAPI project", "interests": "AI startups",
            })
            assert profile.status_code == 200

            pdf = fitz.open()
            page = pdf.new_page()
            page.insert_text((72, 72), "Demo Candidate — Python, SQL and FastAPI")
            pdf_bytes = pdf.tobytes()
            pdf.close()
            resume = client.post("/api/profile/resume", files={"file": ("sample-resume.pdf", pdf_bytes, "application/pdf")})
            assert resume.status_code == 200 and "Python" in resume.json()["text"]

            founder = founders[0]
            generated = client.post(f"/api/emails/generate?founder_id={founder['id']}")
            assert generated.status_code == 200 and generated.json()["generation_mode"] == "local-template"
            draft = client.post("/api/emails", json={
                "founder_id": founder["id"], "subject": generated.json()["subject"], "body": generated.json()["body"],
            })
            assert draft.status_code == 200 and len(client.get("/api/emails").json()) == 1

            monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
            monkeypatch.setenv("SMTP_PORT", "587")
            monkeypatch.setenv("SMTP_USER", "owner@example.com")
            monkeypatch.setenv("SMTP_PASSWORD", "test-not-a-real-password")
            blocked = client.post(f"/api/emails/{draft.json()['id']}/test-send?recipient=founder@example.com")
            assert blocked.status_code == 403
    finally:
        app.dependency_overrides.clear()
        cleanup_user(USER_ONE)


def test_user_data_isolation():
    cleanup_user(USER_ONE)
    cleanup_user(USER_TWO)
    try:
        app.dependency_overrides[get_current_user] = auth_dependency(USER_ONE)
        with TestClient(app) as client:
            assert client.post("/api/profile", json={"name": "User One", "skills": "Python"}).status_code == 200
            founder = client.get("/api/founders").json()[0]
            assert client.post("/api/emails", json={
                "founder_id": founder["id"], "subject": "Private draft", "body": "Belongs to user one.",
            }).status_code == 200
            assert len(client.get("/api/emails").json()) == 1

        app.dependency_overrides[get_current_user] = auth_dependency(USER_TWO)
        with TestClient(app) as client:
            assert client.get("/api/profile").json() is None
            assert client.get("/api/emails").json() == []
            assert client.get("/api/dashboard").json()["drafts"] == 0
    finally:
        app.dependency_overrides.clear()
        cleanup_user(USER_ONE)
        cleanup_user(USER_TWO)


def test_current_user_validates_supabase_user_endpoint(monkeypatch):
    user_id = UUID("33333333-3333-4333-8333-333333333333")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test_key")
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["api_key"] = request.get_header("Apikey")
        captured["authorization"] = request.get_header("Authorization")
        return BytesIO(json.dumps({"id": str(user_id), "email": "test@example.test"}).encode())

    monkeypatch.setattr(main_module.urllib.request, "urlopen", fake_urlopen)
    db = SimpleNamespace(info={})
    request = SimpleNamespace(headers={"authorization": "Bearer supabase-test-token"})
    result = main_module.get_current_user(request, db)
    assert result["id"] == user_id and db.info["user_id"] == user_id
    assert captured["url"] == "https://example.supabase.co/auth/v1/user"
    assert captured["api_key"] == "sb_publishable_test_key"
    assert captured["authorization"] == "Bearer supabase-test-token"


def test_api_rejects_missing_session(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test_key")
    with TestClient(app) as client:
        assert client.get("/api/startups").status_code == 401


def test_gemini_draft_uses_server_key_and_omits_candidate_name(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    profile = SimpleNamespace(
        name="Private Candidate Name", education="MCA", skills="Python, SQL",
        experience="Built a FastAPI project", interests="AI startups",
        resume_text="PRIVATE RESUME TEXT MUST NOT BE SENT",
    )
    startup = SimpleNamespace(name="Example SaaS", sector="SaaS", description="A software platform for small businesses")
    founder = SimpleNamespace(name="Asha Founder", role="Co-founder", startup=startup)
    model_text = json.dumps({
        "subject": "Exploring opportunities at Example SaaS",
        "body": "Hi Asha,\n\nI have experience with Python and SQL and would value learning about your SaaS work.\n\nBest,\n[Candidate]",
    })
    response_body = json.dumps({"candidates": [{"content": {"parts": [{"text": model_text}]}}]}).encode()
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["key_header"] = request.get_header("X-goog-api-key")
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return BytesIO(response_body)

    monkeypatch.setattr(main_module.urllib.request, "urlopen", fake_urlopen)
    result = main_module._gemini_email(profile, founder)
    assert result is not None and result["generation_mode"] == "gemini:gemini-3.1-flash-lite"
    assert "Private Candidate Name" not in json.dumps(captured["payload"])
    assert "PRIVATE RESUME TEXT MUST NOT BE SENT" not in json.dumps(captured["payload"])
    assert captured["key_header"] == "unit-test-key"
    assert result["body"].endswith("Best,\nPrivate Candidate Name")
