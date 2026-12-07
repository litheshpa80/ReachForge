from __future__ import annotations

import json
import os
import re
import secrets
import smtplib
import urllib.error
import urllib.request
from contextlib import asynccontextmanager
from email.message import EmailMessage
from pathlib import Path
from uuid import UUID

import fitz
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from .database import Base, SessionLocal, engine, ensure_sqlite_user_columns, get_db
from .models import EmailDraft, Founder, OutreachEvent, Startup, UserProfile
from .schemas import EmailIn, EventIn, ProfileIn
from .seed import seed_if_empty

# Load optional local settings for Gemini/SMTP. Database settings are loaded by database.py.
load_dotenv(Path(__file__).resolve().parents[1] / '.env')


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_sqlite_user_columns()\n    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ReachForge API",
    version="1.1.0",
    description="Startup founder discovery and responsible outreach MVP",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def require_api_access_token(request, call_next):
    """Require the server-side proxy token for API access when configured."""
    configured_token = os.getenv("API_ACCESS_TOKEN", "").strip()
    if configured_token and request.url.path.startswith("/api/") and request.url.path != "/api/health":
        supplied_token = request.headers.get("x-reachforge-token", "")
        if not secrets.compare_digest(supplied_token, configured_token):
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    return await call_next(request)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> dict:
    """Validate the caller's Supabase access token and bind its identity to this DB session."""
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    publishable_key = (
        os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip()
        or os.getenv("SUPABASE_ANON_KEY", "").strip()
    )
    if not supabase_url or not publishable_key:
        raise HTTPException(503, "Supabase authentication is not configured on the API.")

    authorization = request.headers.get("authorization", "")
    scheme, _, access_token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not access_token.strip():
        raise HTTPException(401, "Sign in to use ReachForge.")

    auth_request = urllib.request.Request(
        f"{supabase_url}/auth/v1/user",
        headers={
            "apikey": publishable_key,
            "Authorization": f"Bearer {access_token.strip()}",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(auth_request, timeout=12) as response:
            user_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (400, 401, 403):
            raise HTTPException(401, "Your session is invalid or expired. Please sign in again.") from exc
        raise HTTPException(503, "Could not verify your ReachForge session.") from exc
    except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(503, "Authentication service is temporarily unavailable.") from exc

    try:
        user_id = UUID(str(user_data.get("id", "")))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(401, "Supabase returned an invalid user identity.") from exc

    # Set before the endpoint's first query so PostgreSQL applies RLS as this user.
    db.info["user_id"] = user_id
    return {"id": user_id, "email": user_data.get("email")}


def _gemini_email(profile: UserProfile, founder: Founder) -> dict | None:
    """Generate a grounded draft with Gemini using minimal, anonymized profile context."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
    startup = founder.startup
    # Do not send the candidate's name, resume text, contact details, or local database IDs.
    facts = {
        "candidate_education": profile.education,
        "candidate_skills": profile.skills,
        "candidate_experience_summary": profile.experience,
        "candidate_interests": profile.interests,
        "company_name": startup.name,
        "company_sector": startup.sector,
        "company_description": startup.description,
        "founder_first_name": founder.name.split()[0],
        "founder_public_role": founder.role,
    }
    prompt = (
        "Write a concise, professional first-contact email draft for a candidate who wants to learn "
        "about possible opportunities at the company. Use only the facts in the supplied JSON. "
        "Do not invent achievements, qualifications, projects, metrics, job openings, hiring activity, "
        "a personal relationship, or facts about the founder beyond their supplied public name and role. "
        "Do not claim the candidate has used the company's product unless the facts explicitly say so. "
        "Relate the candidate's actual listed skills or experience to the company's stated sector/description. "
        "Keep the message natural, specific, respectful, and under 170 words. "
        "Return only JSON with exactly two string fields: subject and body. "
        "Address the founder by first name. End the body with 'Best,\\n[Candidate]' exactly; "
        "the application will replace [Candidate] with the candidate's name after generation. "
        f"FACTS: {json.dumps(facts, ensure_ascii=False)}"
    )
    payload = json.dumps({
        "system_instruction": {
            "parts": [{
                "text": "You are a careful professional email-writing assistant. Ground every claim in the given facts."
            }]
        },
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.35,
            "maxOutputTokens": 650,
        },
    }).encode("utf-8")
    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
        text = result["candidates"][0]["content"]["parts"][0]["text"]
        generated = json.loads(text)
        subject = str(generated.get("subject", "")).strip()
        body = str(generated.get("body", "")).strip()
        if not subject or not body or len(subject) > 250 or len(body) > 3000:
            raise ValueError("Gemini returned an empty or oversized email draft")

        candidate_name = profile.name.strip() or "Candidate"
        body = body.replace("[Candidate]", candidate_name)
        if "[Candidate]" in body:
            raise ValueError("Gemini left an unresolved candidate placeholder")
        if candidate_name not in body:
            body = body.rstrip() + f"\\n\\nBest,\\n{candidate_name}"

        return {
            "subject": subject,
            "body": body,
            "generation_mode": f"gemini:{model}",
            "note": (
                "Generated with Gemini using the candidate's skills, experience summary, interests, "
                "and sourced company context. Candidate name and resume text were not sent to the model. "
                "Review every statement before saving."
            ),
        }
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:350]
        except Exception:
            detail = ""
        print(
            f"[ReachForge Gemini] API returned HTTP {exc.code}: {detail}",
            flush=True,
        )
        return None
    except (OSError, ValueError, KeyError, IndexError, TypeError, urllib.error.URLError, TimeoutError) as exc:
        print("[ReachForge Gemini] Generation unavailable or invalid output:", repr(exc), flush=True)
        return None


def _ollama_email(profile: UserProfile, founder: Founder) -> dict | None:
    """Use local Ollama to select a profile skill; assemble the draft from known facts."""
    model = os.getenv("OLLAMA_MODEL", "").strip()
    if not model:
        return None

    startup = founder.startup
    skills = [
        part.strip()
        for part in re.split(r"[,;\n]", profile.skills or "")
        if part.strip()
    ]
    if not skills:
        return None

    facts = {
        "candidate_skills": skills,
        "startup_name": startup.name,
        "startup_sector": startup.sector,
        "startup_description": startup.description,
    }
    prompt = (
        "Choose the single candidate skill that is most relevant to this startup's stated description. "
        "You MUST copy the skill exactly from candidate_skills; do not invent or rewrite a skill. "
        "Do not infer anything about the founder or hiring. Return valid JSON only: "
        "{\"selected_skill\":\"exact skill from the list\"}. "
        f"FACTS: {json.dumps(facts, ensure_ascii=False)}"
    )
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "num_predict": 40, "num_ctx": 4096},
    }).encode("utf-8")
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
        generated = json.loads(result.get("response", "{}"))
        selected = str(generated.get("selected_skill", "")).strip()
        match = next((skill for skill in skills if skill.casefold() == selected.casefold()), None)
        if not match:
            print("[ReachForge AI] Rejected model skill selection:", repr(selected), flush=True)
            return None

        founder_first = founder.name.split()[0]
        candidate_name = profile.name.strip() or "Candidate"
        body = (
            f"Hi {founder_first},\n\n"
            f"My name is {candidate_name}, and I’m reaching out to learn more about opportunities to contribute at {startup.name}.\n\n"
            f"I’m interested in applying my {match} skills to work in {startup.sector.lower()}, "
            f"particularly the kind of work described by {startup.name}.\n\n"
            f"My background includes {profile.skills.strip()}."
        )
        if profile.interests.strip():
            body += f" I’m particularly interested in {profile.interests.strip()}."
        body += (
            "\n\nWould you be open to a brief conversation about whether my background could be useful to your team?"
            f"\n\nBest,\n{candidate_name}"
        )
        return {
            "subject": f"Exploring opportunities at {startup.name}",
            "body": body,
            "generation_mode": f"ollama:{model}",
            "selected_skill": match,
        }
    except (OSError, ValueError, KeyError, urllib.error.URLError, TimeoutError) as exc:
        print("[ReachForge AI] Local model unavailable or returned invalid output:", repr(exc), flush=True)
        return None

@app.get("/api/health")
def health():
    return {"status": "ok", "product": "ReachForge"}


@app.get("/api/dashboard")
def dashboard(auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "startups": db.query(Startup).count(),
        "founders": db.query(Founder).count(),
        "drafts": db.query(EmailDraft).filter(EmailDraft.user_id == auth_user["id"]).count(),
        "events": db.query(OutreachEvent).filter(OutreachEvent.user_id == auth_user["id"]).count(),
        "verified_emails": db.query(Founder).filter(Founder.email.is_not(None), Founder.email_status == "Verified").count(),
    }


@app.get("/api/profile")
def get_profile(auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == auth_user["id"]).first()
    if not profile:
        return None
    return {
        "id": profile.id,
        "name": profile.name,
        "education": profile.education,
        "skills": profile.skills,
        "experience": profile.experience,
        "interests": profile.interests,
        "resume_text": profile.resume_text,
    }


@app.post("/api/profile")
def save_profile(data: ProfileIn, auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == auth_user["id"]).first()
    if not profile:
        profile = UserProfile(user_id=auth_user["id"])
        db.add(profile)
    for key, value in data.model_dump().items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return {
        "id": profile.id,
        "name": profile.name,
        "education": profile.education,
        "skills": profile.skills,
        "experience": profile.experience,
        "interests": profile.interests,
    }


@app.post("/api/profile/resume")
def upload_resume(file: UploadFile = File(...), auth_user: dict = Depends(get_current_user)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF resume.")
    raw = file.file.read()
    if len(raw) > 8 * 1024 * 1024:
        raise HTTPException(400, "PDF must be smaller than 8 MB.")
    try:
        with fitz.open(stream=raw, filetype="pdf") as document:
            extracted = "\n".join(page.get_text() for page in document)
    except Exception as exc:
        raise HTTPException(400, "Could not read this PDF.") from exc
    if not extracted.strip():
        raise HTTPException(400, "No selectable text was found. Try a text-based PDF.")
    return {
        "filename": Path(file.filename).name,
        "text": extracted[:25000],
        "characters": len(extracted),
    }


@app.get("/api/startups")
def startups(q: str = "", sector: str = "", auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Startup).options(joinedload(Startup.founders))
    if q:
        query = query.filter(
            or_(
                Startup.name.ilike(f"%{q}%"),
                Startup.description.ilike(f"%{q}%"),
                Startup.city.ilike(f"%{q}%"),
            )
        )
    if sector:
        query = query.filter(Startup.sector == sector)
    rows = query.order_by(Startup.name).all()
    return [
        {
            "id": startup.id,
            "name": startup.name,
            "sector": startup.sector,
            "city": startup.city,
            "founded_year": startup.founded_year,
            "description": startup.description,
            "website": startup.website,
            "source_url": startup.source_url,
            "founders": [
                {
                    "id": founder.id,
                    "name": founder.name,
                    "role": founder.role,
                    "email": founder.email,
                    "email_status": founder.email_status,
                }
                for founder in startup.founders
            ],
        }
        for startup in rows
    ]


@app.get("/api/founders")
def founders(q: str = "", auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Founder).options(joinedload(Founder.startup)).all()
    profile = db.query(UserProfile).filter(UserProfile.user_id == auth_user["id"]).first()
    source_text = (
        f"{profile.skills} {profile.interests} {profile.experience}"
        if profile
        else "python software ai data engineering"
    )
    terms = set(re.findall(r"[a-zA-Z]{3,}", source_text.lower()))
    output = []
    for founder in rows:
        startup = founder.startup
        haystack = f"{startup.sector} {startup.description} {startup.name}".lower()
        overlap = sorted(term for term in terms if term in haystack)
        score = min(98, 48 + len(overlap) * 13)
        searchable = f"{founder.name} {startup.name} {startup.sector}".lower()
        if q and q.lower() not in searchable:
            continue
        output.append({
            "id": founder.id,
            "name": founder.name,
            "role": founder.role,
            "email": founder.email,
            "email_status": founder.email_status,
            "startup_id": startup.id,
            "startup": startup.name,
            "sector": startup.sector,
            "city": startup.city,
            "description": startup.description,
            "website": startup.website,
            "source_url": startup.source_url,
            "evidence_url": founder.evidence_url,
            "score": score,
            "match_reasons": overlap[:4] or [
                f"Your profile may align with {startup.sector.lower()}"
            ],
        })
    return sorted(output, key=lambda item: item["score"], reverse=True)


@app.post("/api/emails/generate")
def generate_email(founder_id: int, auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    founder = (
        db.query(Founder)
        .options(joinedload(Founder.startup))
        .filter(Founder.id == founder_id)
        .first()
    )
    if not founder:
        raise HTTPException(404, "Founder not found")
    profile = db.query(UserProfile).filter(UserProfile.user_id == auth_user["id"]).first()
    if not profile:
        raise HTTPException(400, "Save your profile first")

    hosted_draft = _gemini_email(profile, founder)
    if hosted_draft:
        return hosted_draft

    local_draft = _ollama_email(profile, founder)
    if local_draft:
        return {
            **local_draft,
            "note": f"Local Ollama selected the profile skill '{local_draft.get('selected_skill')}' for this startup; the message body is assembled from your profile and sourced company data. Review before saving.",
        }

    name = profile.name.strip() or "there"
    skills = profile.skills.strip() or "software development"
    subject = f"Exploring opportunities at {founder.startup.name}"
    body = (
        f"Hi {founder.name.split()[0]},\n\n"
        f"My name is {name}, and I'm reaching out because I'm interested in the work happening at "
        f"{founder.startup.name}. I noticed your team works in "
        f"{founder.startup.sector.lower()}, an area I'm keen to learn about and contribute to.\n\n"
        f"My background includes {skills}. I'd appreciate the chance to learn whether there may "
        f"be an opportunity to contribute to your team, particularly in a role where I can apply "
        f"these skills and continue growing.\n\n"
        f"Would you be open to a brief conversation?\n\nBest,\n{name}"
    )
    return {
        "subject": subject,
        "body": body,
        "generation_mode": "local-template",
        "note": "Ollama is not configured or unavailable; used the deterministic local template. Review and edit before sending.",
    }


@app.post("/api/emails")
def save_email(data: EmailIn, auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.query(Founder).filter(Founder.id == data.founder_id).first():
        raise HTTPException(404, "Founder not found")
    draft = EmailDraft(user_id=auth_user["id"], founder_id=data.founder_id, subject=data.subject, body=data.body)
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return {
        "id": draft.id,
        "founder_id": draft.founder_id,
        "subject": draft.subject,
        "body": draft.body,
        "status": draft.status,
    }


@app.get("/api/emails")
def list_emails(auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(EmailDraft).filter(EmailDraft.user_id == auth_user["id"]).order_by(EmailDraft.created_at.desc()).all()
    return [
        {
            "id": draft.id,
            "founder_id": draft.founder_id,
            "subject": draft.subject,
            "body": draft.body,
            "status": draft.status,
            "created_at": draft.created_at.isoformat(),
        }
        for draft in rows
    ]


@app.post("/api/emails/{draft_id}/test-send")
def test_send(draft_id: int, recipient: str, auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id, EmailDraft.user_id == auth_user["id"]).first()
    if not draft:
        raise HTTPException(404, "Draft not found")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", recipient):
        raise HTTPException(400, "Enter a valid test email address")
    if db.query(Founder).filter(Founder.email == recipient).first():
        raise HTTPException(403, "Founder addresses are blocked for assignment testing")

    host = os.getenv("SMTP_HOST")
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    port = int(os.getenv("SMTP_PORT", "587"))
    if not all([host, user, password]):
        raise HTTPException(
            400,
            "SMTP is not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER and SMTP_PASSWORD locally.",
        )
    if recipient.strip().lower() != user.strip().lower():
        raise HTTPException(
            403,
            "For this assignment, test sends are restricted to the configured sender address only. Founder outreach is disabled.",
        )

    message = EmailMessage()
    message["Subject"] = "[ReachForge TEST] " + draft.subject
    message["From"] = user
    message["To"] = recipient
    message.set_content(draft.body + "\n\n--- ReachForge test message ---")
    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(message)
    except Exception as exc:
        raise HTTPException(502, f"SMTP test failed: {str(exc)[:180]}") from exc

    draft.status = "Test sent"
    db.add(OutreachEvent(
        user_id=auth_user["id"],
        founder_id=draft.founder_id,
        event_type="Test sent",
        note=f"Test email sent to {recipient}",
    ))
    db.commit()
    return {"status": "sent", "recipient": recipient}


@app.get("/api/events")
def events(auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(OutreachEvent).filter(OutreachEvent.user_id == auth_user["id"]).order_by(OutreachEvent.created_at.desc()).all()
    return [
        {
            "id": event.id,
            "founder_id": event.founder_id,
            "event_type": event.event_type,
            "note": event.note,
            "created_at": event.created_at.isoformat(),
        }
        for event in rows
    ]


@app.post("/api/events")
def add_event(data: EventIn, auth_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.query(Founder).filter(Founder.id == data.founder_id).first():
        raise HTTPException(404, "Founder not found")
    event = OutreachEvent(user_id=auth_user["id"], **data.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return {"id": event.id, "event_type": event.event_type}

