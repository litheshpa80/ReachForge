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

## 2. Deploy the frontend on Vercel

1. Open [Vercel](https://vercel.com/) and sign in with GitHub.
2. Choose **Add New → Project**, import `litheshpa80/ReachForge`, and set **Root Directory** to `frontend`.
3. Keep the Next.js framework preset and the default install/build settings.
4. Add these server-side environment variables before deploying:

| Variable | Value |
|---|---|
| `BACKEND_URL` | The Render API URL, without a trailing slash |
| `BACKEND_ACCESS_TOKEN` | The copied Render `API_ACCESS_TOKEN` |
| `DEMO_USERNAME` | A username you choose for the shared demo |
| `DEMO_PASSWORD` | A long, unique password you share only with intended reviewers |

Do not prefix these variables with `NEXT_PUBLIC_`. They must remain server-side secrets. Then deploy the project.

The frontend uses a Next.js server-side API route to forward requests to FastAPI. The API token is injected server-side and is not sent to browser JavaScript. The Next.js Proxy requires Basic Authentication in production; it returns a configuration error rather than opening the site if the demo credentials are missing.

## 3. Verify the deployment

1. Open the Vercel URL. The browser should ask for the demo username and password.
2. Sign in and confirm the dashboard loads with 12 startups and 29 founder profiles.
3. Open **Find founders**, **My profile**, and **Email studio** and test the main workflow using dummy information.
4. Open `https://YOUR-API.onrender.com/api/health` separately to check the API health response.

## Important demo limitations

- This MVP has one shared SQLite database and does not yet have individual user accounts or per-user data isolation. Anyone given the shared demo credentials can see and change the same candidate profile, saved drafts, and event log. Use dummy data only; do not upload a real resume, enter sensitive personal details, or put SMTP credentials into the demo.
- Render Free web services sleep after 15 minutes without traffic and can take about a minute to wake. Their filesystem is ephemeral: SQLite changes are lost after a restart, spin-down, or redeploy. The startup/founder sample is re-seeded when the API starts, but profiles, drafts, and event history are temporary.
- Ollama runs on the local computer and is not available to the hosted API. The hosted app therefore uses the deterministic draft fallback unless a separate hosted model integration is built.
- SMTP is not configured, and founder outreach remains disabled. Do not add SMTP credentials to the hosted demo.
- This is a portfolio/evaluation deployment, not a production multi-user service. Before real use, add proper user authentication and per-user authorization, migrate to a persistent database, and review privacy and operational controls.

Render documents the Free service limitations here: [Free instances](https://render.com/docs/free). Its FastAPI deployment guide is here: [Deploy a FastAPI app](https://render.com/docs/deploy-fastapi). Vercel's Next.js deployment guide is here: [Deploying Next.js](https://vercel.com/docs/frameworks/nextjs).
