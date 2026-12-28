# Cynbit ScopeAI

AI-Powered Client Discovery, Requirement Engineering and Automated Proposal Generation Platform

Developed by Mithun K V for the AI/ML Engineer Internship Assessment at Cynbit Technologies. This is an independent assessment prototype, not an officially deployed Cynbit product.

![ScopeAI discovery workspace](screenshots/discovery.png)

## How to Access ScopeAI

Run the backend at `http://localhost:8000` and the frontend at `http://localhost:5173`. Swagger is available at `http://localhost:8000/docs`; health is checked at `http://localhost:8000/api/health`.

| Access | URL | Credentials | Purpose |
|---|---|---|---|
| Guest demo | `http://localhost:5173` | No email or password | Try Demo and run a temporary discovery |
| Client | `/login` | Register your own email and password | Save projects, sessions and proposals |
| Administrator | `/admin-login` | Use local `ADMIN_EMAIL` and generated `ADMIN_PASSWORD` | Review dashboard and synthetic demos |

To create administrator credentials, run `cd backend`, activate the virtual environment, install requirements, and run `python setup_env.py`. Read the generated `backend/.env` privately; never publish it. The generated password may differ between installations.

## Quick Start

```bash
git clone https://github.com/Kvmithun/scope_ai.git
cd scope_ai/backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python setup_env.py
python train.py
uvicorn main:app --reload --port 8000
```

In another terminal:

```bash
cd scope_ai/frontend
npm install
npm run dev
```

Guest mode can run without Groq or MongoDB credentials. Groq live inference requires `GROQ_API_KEY`; MongoDB persistence requires `MONGODB_URI`. See `backend/.env.example` for safe placeholders.

## Verification

- Backend: 51 tests passed with `backend/.venv/bin/pytest -q`.
- Frontend: 5 tests passed with `npm test -- --run`.
- Production build: passed with `npm run build`.

These are software verification results, not claims of model accuracy or production deployment.

## Final Documentation

| Document | Purpose | PDF |
|---|---|---|
| AI Opportunity and Business Problem | Business rationale and opportunity analysis | [View PDF](reports/01_AI_Opportunity_and_Business_Problem.pdf) |
| Technical Approach Report | Architecture, AI/ML, retrieval and evaluation | [View PDF](reports/02_Technical_Approach_Report.pdf) |
| Complete Project Documentation | Master application and repository reference | [View PDF](reports/03_Complete_Project_Documentation.pdf) |
| Installation and Execution Guide | Beginner-friendly setup and troubleshooting | [View PDF](reports/04_Installation_and_Execution_Guide.pdf) |
| Project Demonstration Guide | Visual workflow and narration script | [View PDF](reports/05_Project_Demonstration_Guide.pdf) |

**From client requirements to project-ready proposals.** An independent internship prototype. No affiliation, production rollout or official quotation is implied.

![ScopeAI discovery workspace](screenshots/discovery.png)

## Why build this?

A buyer can request a three-page plan while describing a payment-enabled shop. ScopeAI asks what visitors should do, records the answers and compares the scope with a dated service catalogue. The buyer can change the brief, inspect known costs and generate versioned preliminary proposals. Sales can review leads and update the catalogue.

## Start locally

Use Python 3.11 and Node 22. From this directory open two terminals. No provider credentials are required for the local demo.

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_env.py
python train.py
python -m uvicorn main:app --port 8000 --no-access-log
```

```bash
cd frontend
npm ci
npm run dev -- --port 5173
```

Open [ScopeAI](http://localhost:5173), [Swagger](http://localhost:8000/docs) or [health](http://localhost:8000/api/health). Choose **Try demo**. Guest access expires with the token. To reopen projects after logout, register via [Client sign in](http://localhost:5173/login) before starting a project. Use another browser profile for [admin login](http://localhost:5173/admin-login). Read ADMIN_EMAIL and ADMIN_PASSWORD privately in backend/.env. Switch the dashboard from Client projects to Synthetic demos.

## Example

“I picked Launch Website. I need e-commerce with 50 products, UPI, WhatsApp automation and a budget of 30k.”

The store includes the gateway. The regular minimum is ₹42,998. A conditional ₹27,998 minimum depends on availability through 31 January 2027. The 25 excess products require assessment. Review Terms and Evidence before using a figure. The catalogue comes from [Cynbit website development](https://www.cynbit.in/website-development), rechecked on 28 December 2026.

## Configuration

setup_env.py creates backend/.env once, including a random signing key and admin password. Keep it private. The checked-in .env.example lists all settings. Add GROQ_API_KEY and MONGODB_URI separately to enable either service, then restart the API. The default database is cynbit_scopeai. Use a dedicated Atlas database user with read/write permissions for that database and restrict network access to the server. For Groq, create a personal API key in the provider console and confirm GROQ_MODEL access. The default openai/gpt-oss-20b appears in the [Groq structured outputs guide](https://console.groq.com/docs/structured-outputs). Run `python check_connections.py` in backend to ping Atlas and look up the model. Then test a synthetic conversation and restart to check persistence. The reachability check alone does not test generation.

The frontend only needs VITE_API_BASE_URL, defaulting to http://localhost:8000/api. FRONTEND_URL sets the backend's allowed origin. JWT signing is limited to HS256. The default token lifetime is 60 minutes. Upload limits default to 10 MB. Do not upload confidential data. Configured Groq receives the input text, scope and retrieved context.

## Architecture and workflow

- frontend/src contains React, TypeScript, Tailwind, a locally implemented shadcn-style Radix/CVA button, Framer Motion, Lucide, React Router, TanStack Query, Recharts, React Hook Form and Zod.
- backend/main.py exposes FastAPI endpoints. db.py implements async PyMongo and a local SQLite adapter. flow.py runs LangGraph with optional Groq JSON extraction, validation and deterministic offline rules.
- rag.py indexes catalogue.json and sources.json. pricing.py handles typed scope, package selection and INR arithmetic. documents.py reads files and generates PDF and supporting exports.
- train.py produces the joblib classifier and evaluation records. data/ contains synthetic fixtures, model scores and browser checks. reports/ contains editable sources, final PDFs and the report builder. docs/ contains design notes, setup, demo and interview material.

### Optional semantic search

In the activated backend environment run the following once with internet access and sufficient space for PyTorch.

```bash
python -m pip install -r semantic.txt
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
python rag.py
```

Restart the API. The model is loaded from the local cache. SEMANTIC=0 forces lightweight TF-IDF. The active mode is visible in health. Admin catalogue updates rebuild the active index. The JSON file seeds a new database only. Changing knowledge source summaries requires reindexing.

## Verification and evaluation

From backend with the virtual environment activated run `python -m pytest -q`, `python train.py`, `python evaluate.py` and optionally `python samples.py`. The benchmark forces offline extraction. Run `backend/.venv/bin/python reports/build.py` from the repository root to rebuild the reports. Their narrative is a dated snapshot, so update measurements manually after retraining.

From frontend run `npm test` and `npm run build`. For browser verification use a fresh offline development database with both servers running, install Chromium with `npx playwright install chromium --only-shell` and run `node --env-file=../backend/.env browser.mjs`. This creates synthetic sessions and replaces local screenshots. Use only a local development environment with blank provider keys.

| Evidence | Result |
|---|---|
| Pytest local and mock | 50 passed |
| Vitest | 5 passed |
| Chromium | Demo, PDF, upload, restore, mobile width, admin |
| Logistic classifier, 18 manual cases | 66.7% accuracy, 0.600 macro F1 |
| Offline regression, 10 supplied cases | 10 package matches, 10 regular minimum matches |
| Hybrid retrieval | 6/6 relevant results in top three |
| Groq and Atlas | Synthetic conversations and proposal exports verified. A live HTTP 429 also occurred. |
| Real users | Not evaluated |

## Limits and deployment

The synthetic model is weak on ambiguous messages. Offline extraction uses English patterns and short excerpts. Live model responses require separate evaluation. The workflow returns complete validated turns without streaming. The interface uses local component code. Drafting, specification and email use templates. The file parser requires local OCR support for scans. Admin aggregation is intended for small datasets. See [deployment notes](docs/DEPLOYMENT.md) for Docker, Vercel, Render and security gaps. Next priorities are consented evaluation, transactional storage, parser isolation and independent commercial review.

The embedded Noto Sans font is distributed under the SIL Open Font License in backend/FONT-LICENSE. Review third-party dependency licenses before distributing a commercial service.

## Conversation regression

With both services running, use `node conversation.mjs` from frontend to submit four synthetic messages, reload and generate a PDF. Uses the configured providers and creates a labelled demo project. See data/evaluation/conversation.json. The backend uses explicit field edits and catalogue calculations for predictable corrections and commercial questions. Free-form discovery uses Groq when configured.

### Consultation verification

Run `node consultation.mjs dental motorcycle budget document` in frontend with both services running. Omit the names to run the full browser suite. This registers a synthetic client and writes demo records, evaluation JSON, screenshots and PDFs. The document test reads motorcycle.pdf. The suite makes real requests when Groq is configured. It stops on sustained throttling. Install WebKit with `npx playwright install webkit` and run `node webkit.mjs` to simulate a 429 on the first attempt and retry against the API.

The graph uses prompts.v2.json for discovery and technical questions. Prior scope and four abbreviated turns provide context. memory.py merges supported facts and conversation.py composes customer replies. Catalogue calculations and simple corrections can run locally in a hosted session. The used_groq field records whether a validated completion participated in a turn. Some language may be screened or replaced with verified calculations. No token streaming occurs before validation.

Development traces include workflow outcomes, provider format, token count where available and persistence status. They omit message bodies and secrets. Request IDs, revision checks and process-local locks guard retries in this single-worker prototype. Use transactional version checks before scaling. Evidence matching and labelled PDF extraction remain heuristic. Review unpriced work, ambiguous negation, long documents and promotions manually.

From backend, run `python verify_consultations.py` after the browser suite to check the recorded cases, product counts, payment state, PDF bounds, budget comparisons and proposal imports. It writes the dental and motorcycle transcripts to data/evaluation/Transcripts.md. The checks use this catalogue snapshot. The original browser.json and conversation.json are earlier baseline runs. The current dental.json and motorcycle.json include per-turn provenance.
