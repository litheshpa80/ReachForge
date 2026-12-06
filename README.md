# ReachForge

A research-first cold outreach MVP for discovering Indian startup founders and drafting relevant, reviewable introductions.

> **Safety and data note:** The included research sample contains 12 startups and 29 founder profiles. Founder email addresses are deliberately blank; the app does not infer personal addresses. The application never sends to founder records. Test sending is restricted to the configured sender's own email address.

## Features

- Candidate profile form and PDF text extraction with PyMuPDF
- SQLite database seeded with 12 Indian startups and 29 founder profiles
- Startup and founder discovery with search and sector filtering
- Evidence-backed founder detail panel with company context, match reasons and source links
- Transparent keyword-overlap match scores and visible matching terms
- Personalized email drafts: optional local Ollama skill selection, with deterministic no-key fallback
- Editable and saveable email drafts
- Optional SMTP test send, restricted to the configured sender address
- Outreach event log and dashboard
- Source URL stored for every startup and founder record

## Requirements

- Python 3.10+
- Node.js 20.9+
- npm
- Optional: Ollama and a local model for local LLM drafting

## Run locally on Windows (PowerShell)

Open two PowerShell terminals from the project root.

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

API: http://127.0.0.1:8000  
Swagger docs: http://127.0.0.1:8000/docs

### 2. Frontend (second terminal)

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

App: http://localhost:3000

For a production build:

```powershell
npm run build
npm start
```

### 3. Optional local AI with Ollama

The backend uses a deterministic template if local inference is unavailable. With Ollama enabled, the local model selects one skill from the candidate's exact profile skill list that best relates to the startup description; the backend assembles the remaining email from profile and sourced company fields. No hosted API or API key is used:

```powershell
ollama pull qwen2.5:3b
```

Then set this in `backend/.env`:

```env
OLLAMA_MODEL=qwen2.5:3b
```

Make sure the Ollama service is running, then restart the backend. The backend calls only the local endpoint `http://127.0.0.1:11434`. If the model is not configured or unavailable, it falls back to the local template. Review every model-generated claim before saving.

### 4. Optional SMTP test email

Set these values in `backend/.env`:

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your-own-email@example.com
SMTP_PASSWORD=your-app-password
```

Test sending is permitted only to the configured `SMTP_USER` address and the subject is prefixed with `[ReachForge TEST]`. Founder outreach is disabled. Never put real credentials in Git.

## Deployment

- `render.yaml` defines the FastAPI API service for Render.
- Deploy the Next.js frontend from the `frontend/` directory on Vercel.
- The production frontend is protected by shared Basic Authentication and forwards API requests through a server-side route; the API token is not exposed to browser code.
- Set `BACKEND_URL`, `BACKEND_ACCESS_TOKEN`, `DEMO_USERNAME` and `DEMO_PASSWORD` in Vercel. Render generates `API_ACCESS_TOKEN` for the backend.
- Follow `docs/deployment.md` for the full setup and verification steps.

**Hosted-demo warning:** The MVP still uses one shared SQLite database with no per-user isolation. Anyone with the demo credentials can see or change the same profile, drafts and event log. Use dummy information only. Render's free filesystem is temporary, so profile/draft/event data is lost when the free API service restarts or spins down. The seeded startup/founder sample is recreated automatically.

## Tests

From the backend folder:

```powershell
pip install pytest httpx
python -m compileall app run.py
python -m pytest tests -q
```

The smoke test checks health, seed counts, blank founder emails, profile save, PDF text extraction, matching, local-template email drafting, draft persistence and the test-send recipient guard.

## Project structure

```text
ReachForge/
  backend/
    app/
      database.py
      main.py
      models.py
      schemas.py
      seed.py
    tests/
    requirements.txt
    run.py
  frontend/
    src/app/
    src/components/
    package.json
  docs/
    data-sourcing.md
    methodology.md
```

## API overview

- `GET /api/health`
- `GET /api/dashboard`
- `GET|POST /api/profile`
- `POST /api/profile/resume`
- `GET /api/startups`
- `GET /api/founders`
- `POST /api/emails/generate?founder_id=...`
- `POST|GET /api/emails`
- `POST /api/emails/{draft_id}/test-send?recipient=...`
- `GET|POST /api/events`

## Matching and personalisation

The current score is a deliberately simple baseline: tokenize candidate skills, interests and experience; compare with the startup name, sector and description; add 13 points per overlap to a base of 48; cap at 98. The UI shows the overlap terms or a clearly labelled sector-alignment fallback. This is not a semantic fit score or a hiring probability.

The optional local model receives the candidate's listed skills and sourced startup sector/description, then must return one exact skill from the input list. The backend validates that selection and assembles the draft from the candidate profile, founder first name and startup facts. This keeps unsupported founder claims out of the generated sentence. When the local model is unavailable or returns an invalid skill, the deterministic template is used. Every draft remains subject to human review.

## Data and founder-email limitations

The sample has 12 startups and 29 founder profiles. The source links are stored in the records and summarized in `docs/data-sourcing.md`. They support founder/company associations, not claims that a founder is hiring or that their personal email is public.

No direct founder emails are populated or guessed. The methodology explains a source-first approach to contact discovery and verification, including the limitations of syntax/MX checks and a transparent labour-cost estimate per 1,000 records. This is not a verified-email database.

## Known limitations

- Small research sample; source freshness should be checked before any real use. Founder details are limited to public role and company context; full career biographies are not invented.
- Keyword matching is lexical and not a semantic model.
- Ollama is optional; when no local model is configured the deterministic template runs.
- PDF extraction does not automatically classify every resume section.
- SMTP is not preconfigured and test sends only go to the configured sender.
- No authentication, multi-user isolation, inbox sync, bounce tracking or automated follow-ups; this is a local assignment MVP, not a production service.

## Submission notes

See:
- `docs/methodology.md` for the nine requested methodology sections.
- `docs/data-sourcing.md` for the startup/founder source list, discovery process, verification caveats and cost estimate.

## License

For evaluation/demo use. Verify third-party source terms and data freshness before reuse.
