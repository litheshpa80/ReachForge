# ReachForge — Methodology

## Approach

I interpreted the brief as a candidate-first workflow for finding relevant people at Indian startups and preparing a thoughtful first-contact email. The user supplies a professional background; the product presents a small, sourced pool of startups and founders, explains why each may be relevant, and helps the user prepare a personalized introduction.

I moved from the brief to a working local MVP by mapping the requested flow into six areas: candidate profile, startup database, founder discovery, match explanations, email drafting and outreach tracking. The Next.js interface communicates with a FastAPI service backed by SQLite. The user can enter profile details, upload a text-based PDF resume for extraction, browse the startup/founder sample, open a sourced founder detail panel showing the public role, company context, location, match reasons and evidence URL, generate and edit drafts, save drafts and record activity. The sample does not invent personal career histories where the source pages do not provide them.

I prioritized an end-to-end inspectable sample over broad but shallow integrations. Test sending is explicitly restricted to the configured sender's own address; the app never selects a founder email as a recipient.

## Data sourcing

The research sample contains **12 Indian startup records and 29 founder profiles** across fintech, e-commerce, developer tools, SaaS, mobility, healthtech and AI. The sample is Bengaluru-heavy but includes Freshworks' Chennai / San Mateo context. Sources are first-party company pages where available, supplemented by IIT Madras Research Park's Ather Energy profile. The source links are stored in the startup and founder records and are visible in the product.

The sample was selected to make the demonstration concrete and varied, not to claim comprehensive market coverage. The sources establish founder/company associations; they do not establish current hiring intent, a warm relationship, or a publicly available direct email. See `docs/data-sourcing.md` for the source-by-source list and caveats.

## Email-finding method

No direct founder email addresses are included in the database and no personal addresses are inferred from domain patterns. The discovery procedure I would use is: first check official company leadership, press, careers and contact pages; then check professional profiles and company announcements for a business contact explicitly published for professional enquiries; then consider a licensed provider only after reviewing source provenance, permitted use and retention rules.

For verification, validate syntax and inspect DNS MX records. MX records confirm mail infrastructure for a domain, not the existence of a named mailbox. If permitted, use an email-verification provider and retain its timestamp and result; catch-all, accept-all and unknown results remain unverified. Never send a live message to a founder simply to test an address.

**Estimated cost per 1,000 founder records:** the planning model assumes six minutes of researcher time per record (100 hours per 1,000) at a loaded labour rate of ₹300/hour, or **₹30,000 labour per 1,000 records**. Public-page research plus open-source syntax/MX checks has an estimated ₹0 direct software fee. Commercial data credits, paid verification, taxes, hosting and connectivity are excluded. At ten minutes per record, the same model is ₹50,000. This is a transparent labour estimate, not a vendor quote, and it does not guarantee that every record yields a direct founder email. The sample contains no verified direct emails.

## Matching and personalisation

The current match score is a transparent baseline, not a predictive hiring score. It tokenizes the candidate's skills, interests and experience, checks for overlap with the startup's name, sector and description, and adds 13 points per matching term to a base score of 48, capped at 98. The UI displays the matching terms or a labelled sector-alignment fallback.

This approach is explainable and has no paid inference cost, but it is lexical rather than semantic. It may miss synonyms and can overvalue generic words. A stronger version would use role taxonomy, explicit candidate preferences, local embeddings, source-freshness signals and user feedback, while showing the evidence behind each recommendation.

Email generation has two modes. When `OLLAMA_MODEL` is configured, the backend calls the local Ollama service at `127.0.0.1:11434`. The model chooses one skill from the candidate's exact listed skills that best relates to the startup's sourced sector and description. The backend validates that the returned skill is an exact member of the candidate's skill list, then assembles the email from the candidate profile, founder first name and company database fields. This narrow model task avoids asking a small model to invent founder background or hiring context. If Ollama is unavailable or returns a skill that is not in the candidate's list, the app falls back to a deterministic template. Both modes create drafts only; the user must review and edit before any test send.

## Tools and AI used

- ChatGPT was used as a development assistant for planning, code generation, debugging and review.
- Local inference uses Ollama 0.40.21 with `qwen2.5:3b`; it runs on the developer's machine, does not call a hosted model API and requires no API key. The configured value is `OLLAMA_MODEL=qwen2.5:3b` in the gitignored `backend/.env`.
- On December 6, 2026, the local model path was verified through the running API: for the Postman sample, the model selected `Python` from the candidate's listed skills and the backend assembled the email from the profile and startup facts. The smoke test separately verifies the deterministic fallback when the model is disabled.
- PyMuPDF extracts selectable text from PDF resumes. It does not classify every section automatically.
- Public company and institutional pages provide the startup/founder sample; source URLs are retained in the app.

## Tech stack and architecture

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS and Lucide icons.
- **Backend:** Python 3.12, FastAPI and SQLAlchemy.
- **Database:** SQLite, stored locally in the backend folder.
- **Resume extraction:** PyMuPDF.
- **Optional local model:** Ollama over its local HTTP endpoint.
- **Email test:** SMTP configured only through local environment variables.

The browser sends requests to the FastAPI API. FastAPI validates request data, calculates match explanations, generates drafts and reads/writes through SQLAlchemy. The database contains startup, founder, profile, draft and outreach-event tables. SQLite keeps setup simple for the assignment; PostgreSQL and background jobs would be appropriate for a multi-user production service.

## Costs

The local MVP uses open-source libraries and a local database. It has no mandatory API spend. The deterministic template path has no per-email model fee. Optional Ollama inference runs on the user's machine; its cost is local compute and electricity rather than a hosted API charge. Optional SMTP sending uses the user's own provider and account limits.

For the data operation, the planning estimate is ₹30,000 labour per 1,000 founder records under the six-minute / ₹300-per-hour assumption described above, excluding vendor data/verification fees. Hosting, domain registration, paid email credits, monitoring and researcher labour beyond this model are not included. At scale, the likely cost drivers are data acquisition and verification, email infrastructure, model inference if hosted, observability, security and compliance.

## Limitations and trade-offs

- The database is a 12-startup / 29-founder research sample, not a complete directory. Founder detail panels show sourced role and company context; complete personal career biographies are not included unless an evidence page supports them.
- Founder emails are blank; none is marked verified.
- Source links need to be rechecked before any live use.
- Match ranking is keyword-based and is not a semantic fit or hiring-probability model.
- Local model generation is optional and was not exercised in the test run because no Ollama model was installed; the deterministic fallback was tested.
- PDF extraction returns text and requires the user to review and organize it into profile fields.
- SMTP test sending requires local credentials and has not been configured; credentials must never be committed.
- There is no authentication or multi-user isolation. This is a local evaluation MVP, not a production service.
- Outreach activity is manually recorded. There is no inbox sync, bounce tracking, reply classification or automated follow-up.
- Founder outreach to real people is disabled by design for the assignment.

## Beyond the product (brownie points)

I would evolve ReachForge into an evidence-first career outreach workspace. Every recommendation would include source links, source capture time, match reasons and an explanation of uncertainty. A richer startup directory would combine official company pages, accelerator portfolios, verified public registries and opt-in founder submissions, with deduplication and provenance tracking.

I would add role-level opportunity signals, alumni and warm-introduction paths, company watchlists, application briefs and an outreach CRM with reply classification. Matching could use local multilingual embeddings with human-readable evidence for each score. For scale, I would add PostgreSQL, background jobs, rate limiting, audit logs, encrypted secrets, retention controls, suppression lists and data-quality monitoring. The product goal would be relevant, respectful introductions rather than maximizing email volume.
