# ScopeAI verification • 28 December 2026

## Failure analysis

A direct execution of the original dental enquiry entered the informational question route. The terminal question mark suppressed merging, leaving the industry empty. The response builder then combined the recommendation reason, inclusion and an unconfirmed minimum. A previous completion phrase remained in the reported session history but was absent from the executable source at inspection. The resolved defect concerned how the graph handled new input after collecting basic facts. No evidence implicated stale Atlas reads as its cause.

A separate initial live run returned a real Groq 429. Trace data in data/evaluation/trace.json distinguishes this failure from schema rejection and Pydantic validation failures. During repeated runs a model also misread a five-page requirement as confirmation and suggested SEO as a confirmed store feature. Regression tests cover both cases. An early benchmark misrouted a portfolio brief containing a discount instruction. Filtering now runs before routing. A marketplace comparison now asks who sells and fulfils orders before recommending a tier.

## Request lifecycle

1. React submits a turn identifier and the revision displayed to the customer. FastAPI verifies ownership, serialises writes in one process, rejects stale revisions and recognises repeated submissions.
2. The graph retrieves catalogue passages. The hosted path uses prompts.v2.json, a bounded history and confirmed scope. Explicit edits and calculations can stay local. A strict schema rejection can trigger a JSON object request, with a temporary ten-minute preference for the compact contract. Pydantic validates both formats.
3. Evidence and explicit corrections update the scope. Questions and hypothetical budgets can leave it unchanged. The classifier contributes a tier hint. Deterministic rules produce the package, risks, minimums and budget gaps.
4. The final conversation node can answer, ask or offer a proposal even after discovery. Price language comes from the catalogue calculation. The proposal action snapshots a version. Later changes clear the current pointer while retaining old versions.
5. The API saves the turn and snapshots. React refreshes the cache and renders Markdown with raw HTML disabled. A failed provider turn leaves the message available for manual retry. Generation waits for complete validated output.

## Measured checks

- 50 backend tests passed with five native-library deprecation warnings. Five frontend tests passed. The production build passed with a large bundle warning.
- The classifier scored 12 of 18 on synthetic challenge examples. Macro F1 was 0.600. The separate deterministic pipeline matched ten of ten expected packages and minima. Six of six retrieval probes hit in the first three results. These are development fixtures.
- Chromium exercised dental, motorcycle, restaurant, SaaS, low-budget marketplace, technical questions, payment removal, upload and restoration. The cases were recorded across multiple iterations. Fresh dental and motorcycle conversations used three model calls with validated responses each, plus local turns. The trace shows retry attempts separately. Provider output may be combined with verified language. See data/evaluation/Transcripts.md.
- WebKit 27.2 simulated an HTTP 429 at the browser boundary, checked a disabled countdown, then retried the same request identifier against the live API. The backend mock independently checked a 17-second Retry-After and unchanged history. Width checks covered 1440, 1280, 1024 and 390 pixels. Native Safari was opened separately.
- The two downloaded proposals each had three pages. Rendered pages were reviewed and page bounds checked. Reimport of the motorcycle PDF restored 50 products, payment integration, ₹20,000, 30 days and optional automation. The latest upload needed a manual retry in the test after a provider validation error. A prior evidence write failed due to disk capacity and was repeated.
- Service state reported Groq, Atlas and MiniLM + FAISS + TF-IDF. The model used was openai/gpt-oss-20b. No production deployment or external publication took place.

## Important files

Backend changes cover main.py, flow.py, prompts.v2.json, memory.py, conversation.py, pricing.py, documents.py, rag.py, samples.py, test_scope.py and verify_consultations.py. Frontend changes cover src/main.tsx, src/style.css, src/api.ts, src/api.test.ts, package.json, package-lock.json, consultation.mjs and webkit.mjs. The reports, supporting guides, synthetic examples, evaluation evidence, screenshots and package_submission.py were updated.

## Limits

Generated answers can still mention unrequested ideas. They require review. Deterministic price explanations can repeat, and extraction of unfamiliar wording or third-party document layouts is heuristic. No promotional slot or delivery window was confirmed. Multi-collection persistence needs transaction support for production. Test accounts and demo sessions are synthetic and remain isolated in the configured database. No database dump or local secrets are distributed.

