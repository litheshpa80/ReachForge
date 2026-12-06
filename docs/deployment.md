# ReachForge deployment guide

This project is split into a Next.js frontend and a FastAPI backend. The suggested low-cost demo setup is Vercel for the frontend and Render for the API.

## 1. Deploy the API on Render

1. Open [Render](https://render.com/) and sign in with GitHub.
2. Choose **New → Blueprint** and connect the `litheshpa80/ReachForge` repository.
3. Render detects the root `render.yaml`. Review the service named `reachforge-api` and create the Blueprint.
4. Wait for the Python build and deploy to finish.
5. Open the API service's **Environment** page and copy the generated `API_ACCESS_TOKEN` value. Keep it private.
6. Copy the API's public URL, for example `https://reachforge-api.onrender.com`.

The health endpoint is `https://YOUR-API.onrender.com/api/health`.

## 2. Enable hosted AI drafting with Gemini

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey).
2. Create an API key in a project with Gemini API access.
3. In Render, open the `reachforge-api` service → **Environment** → **Add Environment Variable**.
4. Add `GEMINI_API_KEY` as a **Secret** and paste the key as its value.
5. Add `GEMINI_MODEL` as a **Config** with value `gemini-3.1-flash-lite`.
6. Save changes and redeploy the Render service.

The key is used only by FastAPI on Render. Do not put it in Vercel, a `NEXT_PUBLIC_*` variable, frontend source code, or Git. The backend sends the key in Google's `x-goog-api-key` request header. If the Gemini request fails or no key is configured, ReachForge falls back to local Ollama (if running beside the backend) and then its deterministic template.

**Free-tier privacy note:** Google's Gemini API pricing documentation says free-tier content may be used to improve its products. ReachForge deliberately excludes the candidate's name, resume text, email addresses and internal database IDs from Gemini requests, but it does send the candidate's education, skills, experience summary and interests, plus public founder/company context. Use only demo-safe information with the free tier. Review Google's current terms and pricing before using personal, confidential or production data. See [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and [Gemini API key setup](https://ai.google.dev/gemini-api/docs/get-started).

## 3. Deploy the frontend on Vercel

1. Open [Vercel](https://vercel.com/) and sign in with GitHub.
2. Choose **Add New → Project**, import `litheshpa80/ReachForge`, and set **Root Directory** to `frontend`.
3. Keep the Next.js framework preset and the default install/build settings.
4. Add these server-side environment variables:

| Variable | Value |
|---|---|
| `BACKEND_URL` | The Render API URL, without a trailing slash |
| `BACKEND_ACCESS_TOKEN` | The copied Render `API_ACCESS_TOKEN` |
| `DEMO_USERNAME` | A username you choose for the shared demo |
| `DEMO_PASSWORD` | A long, unique password you share only with intended reviewers |

Do not prefix these variables with `NEXT_PUBLIC_`. They must remain server-side secrets. Then deploy the project.

The frontend uses a Next.js server-side API route to forward requests to FastAPI. The API token is injected server-side and is not sent to browser JavaScript. The Next.js Proxy requires Basic Authentication in production; it returns a configuration error rather than opening the site if the demo credentials are missing.

## 4. Verify the deployment

1. Open the Vercel URL. The browser should ask for the demo username and password.
2. Sign in and confirm the dashboard loads with 12 startups and 29 founder profiles.
3. Open **Find founders**, **My profile**, and **Email studio** and test the main workflow using dummy information.
4. Generate a draft. The generation note should show `gemini:gemini-3.1-flash-lite` when hosted AI is active.
5. Open `https://YOUR-API.onrender.com/api/health` separately to check the API health response.

## Important demo limitations

- This MVP has one shared SQLite database and does not yet have individual user accounts or per-user data isolation. Anyone given the shared demo credentials can see and change the same candidate profile, saved drafts, and event log. Use dummy data only; do not upload a real resume, enter sensitive personal details, or put SMTP credentials into the demo.
- Render Free web services sleep after 15 minutes without traffic and can take about a minute to wake. Their filesystem is ephemeral: SQLite changes are lost after a restart, spin-down, or redeploy. The startup/founder sample is re-seeded when the API starts, but profiles, drafts, and event history are temporary.
- Gemini is called from the hosted backend. Free-tier prompts may be used to improve Google's products; see the privacy note above. The API key is stored only as a protected Render environment variable.
- Ollama runs on the local computer and is not available to the hosted API. It remains a fallback for local development.
- SMTP is not configured, and founder outreach remains disabled. Do not add SMTP credentials to the hosted demo.
- This is a portfolio/evaluation deployment, not a production multi-user service. Before real use, add proper user authentication and per-user authorization, migrate to a persistent database, and review privacy and operational controls.

Render documents the Free service limitations here: [Free instances](https://render.com/docs/free). Its FastAPI deployment guide is here: [Deploy a FastAPI app](https://render.com/docs/deploy-fastapi). Vercel's Next.js deployment guide is here: [Deploying Next.js](https://vercel.com/docs/frameworks/nextjs).
