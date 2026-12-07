# ReachForge — Methodology, Data Strategy and Technical Decisions

**Prepared for:** Proofr Founding Full-Stack Tech Internship assignment  
**Date:** 7 December 2026  
**Live tool:** https://frontend-opal-nu-91.vercel.app  
**GitHub:** https://github.com/litheshpa80/ReachForge  
**Research sample:** 12 Indian startups · 29 founder profiles · 0 founder emails guessed or marked verified

## Submission snapshot

The hosted dashboard has been verified with 12 startups, 29 founders, and one saved draft in the evaluation account. Founder email addresses remain blank. The app creates drafts only and does not contact real founders.

## Approach

I interpreted the brief as a candidate-first workflow: a person shares their professional background, ReachForge identifies relevant people at Indian startups, explains why each person may be worth contacting, and helps the candidate prepare a short, personalised introduction. The user—not an automation—decides whether a draft is accurate and what to do next.

I translated the minimal brief into six product areas: candidate profile, startup database, founder discovery, match explanations, email drafting, and outreach tracking. The live product supports profile entry and PDF text extraction, startup and founder search, founder detail panels with source links, match reasons, AI-assisted draft creation, editable and saved drafts, and manually recorded outreach events.

I shipped a hosted version rather than stopping at a local prototype. The frontend is deployed on Vercel, the FastAPI service on Render, and production data is stored in Supabase PostgreSQL. I added email/password sign-in and account-specific data ownership so profiles, drafts, and outreach events are isolated between accounts. Startup and founder research records remain shared and read-only.

The product deliberately favours a small, inspectable research sample over a large directory with weak provenance. The application does not send messages to real founders. A test-send path, where SMTP is configured, is restricted to the signed-in user's own sender address.

## Data sourcing

The current research sample contains **12 Indian startups and 29 founder profiles** across fintech, e-commerce, developer tools, SaaS, mobility, healthtech, and AI. The sample is Bengaluru-heavy and also represents Freshworks' Chennai / San Mateo context. It is a focused demonstration set, not a comprehensive startup directory.

I prioritised startups that make the research workflow varied and useful for a candidate exploring Indian technology companies. For each company, the database stores a source URL; founder rows carry the public evidence page used to support the founder/company association. Sources are first-party company leadership, about, newsroom, or investor-relations pages where available, supplemented by the IIT Madras Research Park profile for Ather Energy.

The sample includes Razorpay, Zerodha, Meesho, Postman, PhonePe, Groww, Freshworks, Ather Energy, Sarvam AI, Rapido, Practo, and CRED. See `docs/data-sourcing.md` for the source-by-source register.

These pages support the public association between a person and a company; they do not establish that a person is hiring, that a vacancy exists, that the candidate has a relationship with the founder, or that a direct email address is publicly available. Source pages should be rechecked before any real-world outreach.

## Email-finding method

No direct founder email addresses are included in the sample, inferred from domain patterns, or marked as verified. I chose not to guess personal addresses. The proposed operating process is:

1. Start with the startup's official website, leadership page, newsroom, careers page, and published contact channels. Prefer a published company recruiting or contact address when an individual's business email is not explicitly public.
2. Check public founder profiles and company announcements for a business contact explicitly published for professional enquiries. Record the exact source URL, capture date, and context.
3. If an address is not public, do not guess common patterns. Consider a licensed business-data provider only after checking source provenance, permitted use, geographic coverage, retention, and deletion terms.
4. Normalize the address and validate syntax. Check the domain's DNS MX records; MX records indicate mail infrastructure but do not prove that a named mailbox exists.
5. Where permitted, use an email-verification provider and retain its result, timestamp, and confidence. Treat catch-all, accept-all, and unknown results as unverified. Never send a live message simply to test an address.
6. Maintain a suppression / opt-out list and comply with applicable privacy, anti-spam, and platform rules before running any real campaign.

**Cost estimate per 1,000 founder records:** the planning model assumes 6 minutes of researcher time per record, or 100 hours per 1,000 records, at a loaded labour rate of INR 300 per hour. Estimated labour is therefore **INR 30,000 per 1,000 records**. Public-page research and open-source syntax / MX checks have an estimated direct software fee of INR 0. This excludes commercial enrichment or verification credits, taxes, hosting, connectivity, and deeper manual investigation. At 10 minutes per record, the same labour model is approximately INR 50,000 per 1,000.

This is a transparent planning assumption, not a vendor quote and not a promise that all records will yield a direct founder email. The current 29-founder sample has no verified direct emails.

## Matching and personalisation

The current ranking is an explainable keyword-overlap baseline, not a predictive hiring score. It tokenises the candidate's skills, interests, and experience, compares those terms with the startup name, sector, and description, adds 13 points for each overlap to a base score of 48, and caps the result at 98. The UI shows matching terms or a clearly labelled sector-alignment fallback.

This method is inexpensive and easy to explain, but it is lexical rather than semantic. It can miss synonyms and may overvalue generic terms. A stronger version would add role taxonomies, explicit candidate preferences, local embeddings, source-freshness signals, and feedback from the candidate while preserving readable evidence for each match.

For email drafting, the deployed backend first tries Gemini 3.1 Flash Lite when its server-side key is configured. The prompt receives the candidate's education, skills, experience summary, interests, and public founder / company context. It does not send the candidate's name, full resume text, contact details, or internal database IDs. The prompt instructs the model not to invent achievements, vacancies, personal relationships, or founder facts. The backend inserts the candidate's name after generation. If the hosted request is unavailable, the backend tries the optional local Ollama skill-selection path and then a deterministic template.

The local Ollama path selects one skill from the candidate's exact listed skills that best relates to the startup's sourced sector and description. The backend validates that the selected skill is present in the candidate's profile before assembling the remaining email from stored profile and company facts. Every generation mode creates a draft only. The user must review and edit the text; no founder email is selected as a recipient.

## Tools and AI used

- ChatGPT was used as a development assistant for problem breakdown, product planning, code drafting, debugging, documentation, and review. The code and product decisions were iterated against the assignment's workflow rather than copied from the reference product.
- The local open-source inference option is Ollama with `qwen2.5:3b`. It runs on the developer's machine through Ollama's local HTTP endpoint and does not require a hosted model API key. The local Postman test on 6 December 2026 selected Python from the candidate's listed skills; the backend then assembled the email from the candidate profile and stored company facts. The deterministic template remains available if local inference is not configured or fails validation.
- The hosted demonstration currently uses Gemini 3.1 Flash Lite through a server-side API key on Render so that email drafting works in the deployed environment. This is an optional hosted enhancement, not a requirement for local operation. The key is kept on the backend and is not included in the repository or browser bundle. Gemini receives only a limited profile summary and public company / founder context; demo-safe information should be used, and the provider's current data-use terms and quotas should be checked before using personal or confidential data.
- PyMuPDF extracts selectable text from uploaded PDF resumes; it does not automatically classify every resume section.
- Other tools and services used include Next.js / React, FastAPI, SQLAlchemy, PostgreSQL, Supabase Auth, GitHub, Vercel, and Render.

## Tech stack and architecture

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS, and Lucide icons. The frontend is hosted on Vercel and uses Supabase's SSR client for email/password sessions.
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, and psycopg 3. The API is hosted on Render. A server-side Next.js route forwards the signed-in user's access token to FastAPI; the backend validates the token with Supabase Auth before allowing protected API operations.
- **Production database:** Supabase PostgreSQL. Local development and tests can use SQLite with no database setup. The backend sets a transaction-local authenticated role and JWT claims for each verified user. PostgreSQL row-level security enforces that profiles, email drafts, and outreach events belong to the signed-in user. Startup and founder records are available to authenticated users as shared read-only research data.
- **Application tables:** `startups`, `founders`, `profiles`, `email_drafts`, and `outreach_events`. The database contains foreign-key relationships between startups and founders, and between founders and saved drafts / events. A seed routine creates the sample startup and founder data when the database is empty. The production `DATABASE_URL` is stored only in Render environment configuration; Supabase secrets and API keys are not committed to GitHub.

The hosted frontend is available at https://frontend-opal-nu-91.vercel.app and the source repository is https://github.com/litheshpa80/ReachForge. The backend service is https://reachforge-api-bjui.onrender.com.

## Costs

The current demonstration uses the Render Free web-service tier, Vercel Hobby hosting, and a Supabase project whose project-cost estimate was shown as $0 per month at setup. Free tiers have limits: the Render service can sleep after inactivity, API wake-up can be delayed, and usage or plan terms can change. The database itself is persistent across backend restarts and deployments.

The core local workflow has no mandatory hosted inference cost: SQLite, FastAPI, SQLAlchemy, PyMuPDF, and the deterministic template are open-source / local components. Optional Ollama inference uses local compute and electricity. The deployed Gemini integration is usage- and quota-dependent; no fixed Gemini cost is assumed here. The SMTP path is not configured for the hosted demo, and there are no paid data-enrichment or email-verification credits in the sample.

The separate data-research labour estimate is INR 30,000 per 1,000 founder records under the six-minute / INR 300-per-hour assumption described above. At scale, likely cost drivers include verified data acquisition, email infrastructure, hosted model inference if retained, monitoring, security, compliance, and researcher time.

## Limitations and trade-offs

- The database is a 12-startup / 29-founder sample, not a complete directory. Founder details are limited to the public role and company context supported by the source pages; personal career histories are not invented.
- Founder email addresses are blank; none is guessed or marked verified. Source pages can change and should be revisited before live use. The matching score is keyword-based and is not a semantic fit score or hiring-probability model.
- Hosted Gemini is an optional deployment enhancement and requires a server-side API key; use demo-safe data and check current provider terms and quotas. Local Ollama is optional and unavailable to the hosted backend unless a separate reachable local inference service is deliberately configured. The deterministic template is the no-model fallback.
- PDF extraction returns text and still requires the user to review and organise the information. The hosted SMTP service is not configured. The test-send path is intended for the user's own configured address; founder outreach is disabled for the assignment.
- Outreach activity is manually recorded. There is no inbox sync, bounce tracking, reply classification, automated follow-up, account recovery UI, rate-limit / CAPTCHA layer, or admin user-management interface. Backend regression tests cover account-level data filtering; a separate live two-account walkthrough remains a recommended final privacy check before inviting external users.

## Beyond the product (brownie points)

I would evolve ReachForge into an evidence-first career outreach workspace. Each recommendation would include source links, source-capture time, match reasons, and an explanation of uncertainty. The directory would combine official company pages, accelerator portfolios, verified public registries, and opt-in founder submissions, with deduplication and provenance tracking.

I would add role-level opportunity signals, alumni and warm-introduction paths, company watchlists, application briefs, and an outreach CRM with reply classification. Matching could progress from keyword overlap to local multilingual embeddings and role taxonomies, while keeping human-readable evidence for each score.

For scale, I would add background jobs, rate limiting, audit logs, encrypted secrets, retention controls, opt-out / suppression management, source-freshness monitoring, and data-quality checks. I would also add a robust account recovery path, abuse controls, consent and privacy workflows, and operational observability. The product goal would be relevant, respectful introductions—not maximising email volume.
