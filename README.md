# ReachForge

A research-first cold outreach MVP for discovering Indian startup founders and drafting relevant, reviewable introductions.

> **Safety and data note:** The included research sample contains 12 startups and 29 founder profiles. Founder email addresses are deliberately blank; the app does not infer personal addresses. The application never sends to founder records. Test sending is restricted to the configured sender's own email address.

## Features

- Candidate profile form and PDF text extraction with PyMuPDF
- SQLite for local development and persistent Supabase PostgreSQL in production, seeded with 12 Indian startups and 29 founder profiles
- Startup and founder discovery with search and sector filtering
- Evidence-backed founder detail panel with company context, match reasons and source links
- Transparent keyword-overlap match scores and visible matching terms
- Hosted Gemini email drafting (server-side API key), optional local Ollama fallback, and deterministic no-key fallback
- Editable and saveable email drafts
- Optional SMTP test send, restricted to the configured sender address
- Outreach event log and dashboard
- Source URL stored for every startup and founder record

## Requirements

- Python 3.10+
- Node.js 22+
- npm
- Optional: Gemini API key for hosted AI drafting; Ollama and a local model for local LLM drafting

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

### 3. Optional hosted AI with Gemini

For the deployed Render backend, add `GEMINI_API_KEY` as a protected Secret environment variable and `GEMINI_MODEL=gemini-3.1-flash-lite` as a Config. See `docs/deployment.md` for setup. The API key stays on Render and is never sent to the browser. The backend sends only education, skills, experience summary, interests, and public founder/company context; it does not send the candidate's name, full resume text, contact details, or internal database IDs. Google's free-tier policy says submitted content may be used to improve its products, so use demo-safe information only and review the current terms before sending personal or confidential data. If Gemini is not configured or unavailable, the backend tries local Ollama and then the deterministic template.

### 4. Optional local AI with Ollama

The backend uses a deterministic template if hosted and local inference are unavailable. With Ollama enabled, the local model selects one skill from the candidate's exact profile skill list that best relates to the startup description; the backend assembles the remaining email from profile and sourced company fields:

```powershell
ollama pull qwen2.5:3b
```

Then set this in `backend/.env`:

```env
OLLAMA_MODEL=qwen2.5:3b
```

Make sure the Ollama service is running, then restart the backend. The backend calls only the local endpoint `http://127.0.0.1:11434`. If the model is not configured or unavailable, it falls back to the local template. Review every model-generated claim before saving.

### 5. Optional SMTP test email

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
- Supabase email/password authentication protects each workspace. Profiles, drafts and outreach history are isolated by user with PostgreSQL RLS; the startup/founder catalog remains shared read-only.
- The Next.js server-side proxy forwards each signed-in user's verified Supabase access token to FastAPI. The backend verifies it with Supabase Auth and applies the user identity to PostgreSQL RLS.
- Configure `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in Vercel, and `SUPABASE_URL` plus `SUPABASE_PUBLISHABLE_KEY` in Render. Keep `BACKEND_ACCESS_TOKEN` server-side; Render generates `API_ACCESS_TOKEN`.
- Add DATABASE_URL in Render with the Supabase Session pooler connection string so hosted profiles, drafts and events persist.
- Follow `docs/deployment.md` for the full setup and verification steps.

**Hosted-demo note:** The hosted API uses persistent Supabase PostgreSQL. Each account has its own profile, drafts and outreach history, enforced by row-level security. Startup and founder research records are shared and read-only. Use demo-safe profile data and keep all server-side secrets private.

## Tests

From the backend folder:

```powershell
pip install pytest httpx
python -m compileall app run.py
python -m pytest tests -q
```

The smoke tests check health, seed counts, blank founder emails, profile save, PDF text extraction, matching, local-template fallback, mocked Gemini request privacy/key handling, draft persistence and the test-send recipient guard.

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

Hosted Gemini receives the candidate's education, skills, experience summary and interests plus public founder/company context; the candidate's name and full resume are withheld and injected/retained server-side. Its prompt forbids invented achievements, job openings, or founder claims. If hosted Gemini is not configured or unavailable, the optional local Ollama skill selector is tried; otherwise the deterministic template is used. Every draft remains subject to human review. Free-tier Gemini prompts may be used to improve Google products; see `docs/deployment.md` before using personal or confidential data.

## Data and founder-email limitations

The sample has 12 startups and 29 founder profiles. The source links are stored in the records and summarized in `docs/data-sourcing.md`. They support founder/company associations, not claims that a founder is hiring or that their personal email is public.

No direct founder emails are populated or guessed. The methodology explains a source-first approach to contact discovery and verification, including the limitations of syntax/MX checks and a transparent labour-cost estimate per 1,000 records. This is not a verified-email database.

## Known limitations

- Small research sample; source freshness should be checked before any real use. Founder details are limited to public role and company context; full career biographies are not invented.
- Keyword matching is lexical and not a semantic model.
- Gemini is optional; when no hosted API key is configured or the API is unavailable, ReachForge tries local Ollama and then the deterministic template.
- PDF extraction does not automatically classify every resume section.
- SMTP is not preconfigured and test sends only go to the configured sender.
- Inbox sync, bounce tracking, automated follow-ups, account recovery UI and admin/user management are not included. Review Supabase Auth email-confirmation and redirect settings before inviting users.

## Submission notes

See:
- `docs/methodology.md` for the nine requested methodology sections.
- `docs/data-sourcing.md` for the startup/founder source list, discovery process, verification caveats and cost estimate.

## License

For evaluation/demo use. Verify third-party source terms and data freshness before reuse.
