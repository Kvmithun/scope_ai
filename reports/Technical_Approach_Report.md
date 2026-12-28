# Cynbit ScopeAI - Technical Approach and Implementation Report
> Independent internship prototype • Engineering assessment • December 2026
## Abstract
ScopeAI converts project descriptions and documents into an editable brief, an indicative package and preliminary exports. The central engineering question is how to keep uncertain language interpretation separate from commercial arithmetic while preserving a usable conversation.
## Problem definition
An enquiry may name a package, contradict itself about payment or describe a feature planned for a later phase. A single text completion cannot authorise a price. The service records structured facts, flags conflicts and computes only known costs. Human review remains necessary.
## High-level system architecture
! React client | FastAPI | LangGraph | Pricing
! API session | Store adapter | Atlas or SQLite
The browser uses React, Vite and TypeScript with React Router and TanStack Query. The API owns authorisation, files, retrieval, orchestration, versioning and document output. The storage adapter selects async PyMongo with a URI or local SQLite without one.
> Tested configuration • Local SQLite, deterministic extraction, MiniLM, FAISS, TF-IDF and a synthetic intent model. A live Groq and Atlas test also verified a synthetic project.
---
# From enquiry to scope
## Client discovery sequence
! Client submits | API checks owner | Agent updates | Update view
The frontend posts a message or file to a session. FastAPI checks the token and project owner. The graph combines confirmed facts with four bounded turns and the previous question. It omits document bodies from history. On success, the API saves the turn and requirement snapshot. Query invalidation refreshes the conversation, estimate and side panel.
## AI processing pipeline
! Input | Groq or local edit | Merge evidence | Rules
! Scope + retrieval | Reply policy | Chat + actions
PyMuPDF reads text by page. Empty pages try local OCR. The DOCX parser includes table cells. TXT input requires UTF-8. ScopeAI proposal imports use labelled client sections and discard estimates, architecture and package descriptions. Parsing uses memory buffers and upload spooling. Limits include 10 MB by default, 50 PDF pages and 24,000 extracted characters. DOCX expansion has a separate size guard.
## Handling uncertainty
The Pydantic model distinguishes false from unknown. Separate arrays hold optional, future and excluded needs. Skipped keys remain missing but leave the current question queue. Evidence in offline mode is a short excerpt per turn. Long documents and scanned layouts need manual inspection.
> Before production, isolate parsers in resource-limited workers. A timeout around an HTTP request cannot reliably stop a native parser thread.
---
# Retrieval and language model
## RAG pipeline
! Service chunks | Vector index | Top three | Two excerpts
The catalogue supplies one chunk per package plus terms and service summaries. sources.json adds public research with URLs and verification dates. The index collapses whitespace. A digest of the encoder name and chunk text identifies a local FAISS index for reuse.
## Similarity and fallback
Sentence Transformers encodes text with all-MiniLM-L6-v2. IndexFlatIP searches normalised vectors by inner product. The hybrid score combines 60% embedding similarity with 40% lexical cosine. TF-IDF alone runs if the local model is absent. Scores at or below 0.12 are dropped. These weights need tuning on real queries.
## Model and prompt contract
Groq lists openai/gpt-oss-20b for structured outputs. Its configurable ID allows later comparison with larger models. GPT-OSS uses a strict JSON schema with Pydantic validation. After a schema request fails with HTTP 400, the worker uses a compact JSON contract for ten minutes. A rejected schema request can retry in JSON object mode. The graph routes explicit edits, commercial questions and proposal actions locally before invoking a provider.
prompts.v2.json requests an answer, question, intent, optional ideas and a typed patch. memory.py applies corrections. conversation.py composes the response from screened language and verified amounts. The app screens the question for obvious pricing or guarantee language. HTTP 429 stops immediately. The client retains the draft and honours Retry-After. Other transient failures get at most two attempts. A configured provider failure returns an error. No fallback response impersonates Groq.
> Prompt controls reduce exposure but cannot guarantee injection resistance. The model has no write tools and never supplies the arithmetic.
---
# A second signal for intent
## Dataset design
Nine classes span small sites, business tiers, commerce, custom apps, automation, maintenance, redesign and unclear requests. Eight scenario families per class each appear in five randomly selected communication frames. This produces 360 synthetic examples using seed 24. The wording is deliberately limited and shares framing across labels.
## Grouped model selection
Withhold two scenario families per class for validation. The six remaining families give 270 training examples and 90 validation examples. All variants of each scenario stay together. A separate challenge set contains two manually written requests per class with no generated frame.
! Text | Word + char TF-IDF | Linear model | Intent hint
The feature union combines word unigrams and bigrams with character boundary n-grams of length three through five. This preserves short phrases and parts of misspelled words. Logistic regression competes against a linear support vector classifier. Macro F1 on grouped validation selects the estimator before final refitting.
## Error analysis
The selected logistic model mistook weekly blog backup for Business Pro. The word blog outweighed maintenance intent. Both vague challenge requests received specific classes. A low-probability prediction below 0.30 is treated as uncertain in the logistic path. This heuristic needs calibration. A hint can influence the business tier only when page count is absent.
> Keep model files local and trusted. Running train.py regenerates the dataset, model and full per-class reports. The archive excludes executable joblib artefacts.
---
# Orchestration and decisions
## Agent workflow
! Retrieve | Extract | Clarify | Recommend
! Validate | Price | Ask / review / outline
Retrieval precedes extraction so a single model request can include relevant evidence. Clarification checks missing facts. Recommendation applies deterministic precedence. Pricing still runs for incomplete briefs to expose a provisional minimum. Conditional edges send unresolved custom items to review, missing fields to a question and ready scope to an outline.
## Recommendation policy
SaaS, real-time availability and bespoke workflows favour custom development. A store administrator alone does not. Direct checkout favours commerce. Redesign and maintenance have their own paths. Page limits, integrations, SEO and CMS guide website tiers. Client selection is compared with the resulting recommendation. Reviewers can override the package and trigger recalculation.
## Human review boundary
The graph records the next state. PDF creation and human decisions are separate authenticated API actions. An explicit generation request snapshots the current draft, including open risks. Approval requires a current proposal and rejects unresolved contradictions or unknown line items. A scope change invalidates the current version but preserves history.
> The system supports preliminary drafts with incomplete facts. Approval is a workflow label, never an executed contract. Revision checks and request identifiers protect chat retries in one API process. Multiple workers need database compare-and-set writes.
---
# Commercial integrity
## A calculation a reviewer can repeat
| Component | Regular | Conditional
| Store including gateway | ₹39,999 | ₹24,999
| WhatsApp automation | ₹2,999+ | ₹2,999+
| Product setup beyond 25 | Open | Open
| Known minimum | ₹42,998 | ₹27,998
If automation becomes optional and the budget falls to ₹20,000, the regular gap becomes ₹19,999 and the conditional gap ₹4,999. The example has 50 products. The additional 25 have no published unit price. The budget of ₹30,000 cannot be confirmed even under the conditional offer. The payment gateway is already included. A WhatsApp contact button alone does not trigger automation pricing.
## Representation
The catalogue uses integer rupees. Payment amounts are calculated in paise by multiplying the regular minimum by 50, 30 and 20. The resulting advance is ₹21,499, design amount ₹12,899.40 and final amount ₹8,599.60. Open ranges suppress an upper bound. Recurring care sits outside milestones.
## Export contract
Versioned snapshots feed ReportLab, a Unicode font and flowable tables. A separate endpoint serves requirements JSON, a CSV and text views for the business brief, specification and follow-up. Drafts expose assumptions, exclusions, risks and the source URL. Estimated values exclude tax, domain, hosting and third-party costs.
> Catalogue source • https://www.cynbit.in/website-development • rechecked 28 December 2026. Slot availability remains unknown.
---
# Persistence and access
## Database relationships
! User | Discovery session | Requirement versions
! Session | Lead + proposal | Proposal versions
The same session ID joins messages, extracted documents, requirements, estimates in session snapshots, leads and usage records. Proposal version IDs identify downloads. Service catalogue versions, knowledge sources and model evaluations support admin views. Audit records track review and catalogue actions.
## API and access model
FastAPI exposes schema documentation at /docs. Registration creates clients. The environment seeds an admin account. Argon2 verifies passwords. HS256 tokens identify an email and expiry. The API loads the role on protected calls, returns 404 for unrelated projects and checks ownership again before export.
## Operational boundaries
MongoDB uses unique email and owner/time indexes. Pydantic checks inputs at the API layer. Multi-collection writes are separate operations. A crash could leave a partial update. Use transactions or an outbox before scaling. Session history is paginated after loading records and the admin view currently aggregates in the browser.
## Privacy work remaining
Guests depend on browser storage and token lifetime. Shared devices, retention, deletion requests, AI provider consent, cross-origin policy and encrypted backups need review. Limit this prototype to synthetic examples. Replace process-local throttling with a shared quota and centralise redacted development traces before external access.
---
# Evaluation and failure cases
> Chromium verified a live Groq enquiry and Atlas persistence. A later repeat hit a rate limit. Real-world quality, throughput and business impact remain unmeasured.
| Classifier | Validation accuracy | Challenge accuracy | Challenge macro F1
| Logistic regression | 43.3% | 66.7% | 0.600
| Linear SVM | 38.9% | 66.7% | 0.600
The selected model got 12 of 18 challenge labels right. Macro precision was 0.611 and recall 0.667. With two examples per class, a single error can change class recall by 50 percentage points. See models.json for errors and confusion matrices.
## System regression benchmark
The offline pipeline matched 10 of 10 expected packages and 10 of 10 regular minima, including a null price for the unclear request. Six of six retrieval probes found the target in the top three. Three of ten cases routed to review. Mean graph time was 54.70 ms on this local run, excluding model loading and network calls.
These scenarios guided implementation. Passing them tests regression behaviour and does not establish generalisation. The negation, future-feature and injection cases cover specific phrases. Paraphrases can still escape the offline rules.
## Verification
50 Pytest cases and five Vitest checks passed. Chromium exercised the demo, PDF download, upload, history restoration, mobile width, admin dashboard and evaluation view. WebKit tested a simulated 429, retry and refresh across four widths. Live traces also recorded HTTP 429. No real-world extraction precision, recall or unsupported-claim rate is reported.
---
# Product walkthrough
## Discovery workspace
@ discovery
The buyer sees the next question and provisional scope together. The header shows the configured services. A scope review label identifies locally handled turns.
## Cost review
@ estimate
The estimate separates the known minimum, recurring charges, conditional offer and unpriced work. Full-resolution screens are included separately.
---
# Deployment and next decisions
## Deployment architecture
! Vercel SPA | Render API | Atlas + Groq
Build the frontend with Vite and set the public API base at build time. Use one Docker API instance with a matching frontend origin and secrets configured on the server. The lightweight image trains the linear classifier during build and defaults to TF-IDF. Production requires both providers.
## Capacity and cost
Model weights and PyTorch can dominate cold start and resident memory. Cache MiniLM before enabling semantic mode. Benchmark a single worker before multiplying replicas. Estimate inference cost from measured input and output tokens per turn and current provider rates. Add database storage, backup, runtime and reviewer time.
## Execution roadmap
1. Verify Groq output and Atlas ownership, persistence and deletion in a separate staging database. Review price snapshots with a catalogue owner.
2. Collect consented, independently labelled briefs. Evaluate field-level extraction, retrieval misses, unsupported claims, latency percentiles and reviewer corrections. Include multilingual and scanned examples.
3. Isolate parsing, harden authentication and quota controls, then run a shadow pilot. Expand only if review time falls without more scope or pricing errors.
## References and evidence
Groq model support • https://console.groq.com/docs/structured-outputs
Hosting • https://render.com/docs/blueprint-spec
Frontend • https://vercel.com/docs/frameworks/frontend/vite
Public documentation checked in December 2026. Implementation evidence is in backend/, frontend/src/ and data/evaluation/. Hosting configurations have not been deployed.
