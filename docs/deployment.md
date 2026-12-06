# ReachForge deployment guide

The app uses SQLite automatically for local development. The hosted FastAPI service uses Supabase PostgreSQL through the server-side DATABASE_URL setting, so profiles, drafts and outreach events persist across Render restarts and deploys.

## 1. Configure the ReachForge Supabase database

A separate project named **ReachForge-DB** has already been created in the Mumbai region. The five application tables and their relationships are in place, with row-level security enabled. The existing community-library project was not changed; community-library-test is paused to free the account's second active free-project slot.

1. Open [Supabase](https://supabase.com/dashboard) and select **ReachForge-DB**.
2. Open **Connect** at the top of the project.
3. Choose **Session pooler** and copy the connection string. Use the one on port 5432; do not use the Transaction pooler string on port 6543.
4. Replace [YOUR-DATABASE-PASSWORD] in the copied string with the database password. If you don't know it, use **Reset database password** in the Connect dialog or Database Settings → Database access → Password access.
5. Keep the full connection string private. Do not put it in Git, frontend variables, or chat.

Use the exact hostname and username shown by Supabase. Do not construct the pooler hostname manually. Any reserved characters in the database password must be percent-encoded in the URI.

## 2. Set the PostgreSQL URL on Render

1. Open [Render](https://render.com/) and select the existing reachforge-api service.
2. Open **Environment** → **Add Environment Variable**.
3. Add DATABASE_URL and paste the complete Supabase **Session pooler** connection string as a secret value.
4. Save changes and let Render redeploy the service.
5. Open the Render logs and confirm the service starts without a database connection error.

The backend uses SQLAlchemy with the psycopg 3 driver, requires SSL, and keeps a small connection pool for the long-running API process. If DATABASE_URL is not set, it falls back to SQLite for local development.

The current hosted demo database was clean before migration: it had the seeded sample only, with no saved profile, drafts or outreach events to transfer. On first startup against PostgreSQL, the existing seed routine creates the 12 startup and 29 founder sample records automatically. No founder email addresses are guessed or inserted.

## 3. Enable hosted AI drafting with Gemini

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey).
2. Create an API key in a project with Gemini API access.
3. In Render, open the reachforge-api service → **Environment** → **Add Environment Variable**.
4. Add GEMINI_API_KEY as a **Secret** and paste the key as its value.
5. Add GEMINI_MODEL as a **Config** with value gemini-3.1-flash-lite.
6. Save changes and redeploy the Render service.

The key is used only by FastAPI on Render. Do not put it in Vercel, a NEXT_PUBLIC_* variable, frontend source code, or Git. The backend sends the key in Google's x-goog-api-key request header. If the Gemini request fails or no key is configured, ReachForge falls back to local Ollama (if running beside the backend) and then its deterministic template.

**Free-tier privacy note:** Google's Gemini API pricing documentation says free-tier content may be used to improve its products. ReachForge deliberately excludes the candidate's name, resume text, email addresses and internal database IDs from Gemini requests, but it does send the candidate's education, skills, experience summary and interests, plus public founder/company context. Use only demo-safe information with the free tier. Review Google's current terms and pricing before using personal, confidential or production data. See [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and [Gemini API key setup](https://ai.google.dev/gemini-api/docs/get-started).

## 4. Deploy the frontend on Vercel

1. Open [Vercel](https://vercel.com/) and sign in with GitHub.
2. Choose **Add New → Project**, import litheshpa80/ReachForge, and set **Root Directory** to frontend.
3. Keep the Next.js framework preset and the default install/build settings.
4. Add these server-side environment variables:

| Variable | Value |
|---|---|
| BACKEND_URL | The Render API URL, without a trailing slash |
| BACKEND_ACCESS_TOKEN | The Render API_ACCESS_TOKEN |
| DEMO_USERNAME | A username you choose for the shared demo |
| DEMO_PASSWORD | A long, unique password you share only with intended reviewers |

Do not prefix these variables with NEXT_PUBLIC_. They must remain server-side secrets. Then deploy the project.

The frontend uses a Next.js server-side API route to forward requests to FastAPI. The API token is injected server-side and is not sent to browser JavaScript. The Next.js Proxy requires Basic Authentication in production; it returns a configuration error rather than opening the site if the demo credentials are missing.

## 5. Verify the deployment

1. Open the Vercel URL. The browser should ask for the demo username and password.
2. Sign in and confirm the dashboard loads with 12 startups and 29 founder profiles.
3. Open **Find founders**, **My profile**, and **Email studio** and test the main workflow using dummy information.
4. Generate a draft. The generation note should show gemini:gemini-3.1-flash-lite when hosted AI is active.
5. Save a test profile and a draft, then restart/redeploy the Render service and confirm they remain present.
6. Open the Render API health endpoint separately to check the API health response.

## Important demo limitations

- The hosted service now stores its data in persistent Supabase PostgreSQL rather than Render's ephemeral filesystem. Local development still uses SQLite unless DATABASE_URL is set.
- This MVP still has one shared profile and no individual user accounts or per-user data isolation. Anyone with the shared demo credentials can see and change the same candidate profile, saved drafts and event log. Use dummy data only; do not upload a real resume or enter sensitive personal details.
- Render Free web services sleep after 15 minutes without traffic and can take about a minute to wake. This affects API availability, but PostgreSQL data remains in Supabase across Render restarts and deploys.
- Gemini is called from the hosted backend. Free-tier prompts may be used to improve Google's products; see the privacy note above. The API key is stored only as a protected Render environment variable.
- Ollama runs on the local computer and is not available to the hosted API. It remains a fallback for local development.
- SMTP is not configured, and founder outreach remains disabled. Do not add SMTP credentials to the hosted demo.
- This is a portfolio/evaluation deployment, not a production multi-user service. Before real use, add proper user authentication and per-user authorization, plus review privacy and operational controls.

Render documents the Free service limitations here: [Free instances](https://render.com/docs/free). Its FastAPI deployment guide is here: [Deploy a FastAPI app](https://render.com/docs/deploy-fastapi). Vercel's Next.js deployment guide is here: [Deploying Next.js](https://vercel.com/docs/frameworks/nextjs).
