# ScopeAI demonstration guide
> Two-minute product demo • Use synthetic information. Open http://localhost:5173 after starting both services. The status badge identifies the active providers.
## 0:00–0:25 • Introduce the mismatch
Choose Motorcycle store and click Try demo. The buyer picked Launch but needs checkout, 50 products, UPI, card payments and automation. Explain that choosing the wrong package is a plausible problem to test.
## 0:25–0:55 • Complete the brief
Say “My maximum is ₹20,000. Make WhatsApp automation optional. I need to launch within 30 days.” Open Requirements and inspect the product count, budget and automation fields. Show the evidence and the catalogue link. Use the saved project for later edits.
## 0:55–1:30 • Review costs
Open Package and Estimate. The store includes the payment gateway. Automated messages now appear separately from ₹2,999. The 25 products beyond the setup limit still need assessment. Show the ₹19,999 regular shortfall and the ₹4,999 conditional shortfall.
## 1:30–2:00 • Generate and revisit
Ask “What can I postpone?” and then “Generate my proposal.” Click Generate Proposal and download the PDF. Show the milestone table. Use Previous sessions to reopen the conversation. For the file route, start another discovery and upload 11.docx or reimport the downloaded PDF. Confirm the client budget stays separate from pricing.
> For administrator review, use a separate browser profile at /admin-login. Read the generated credentials privately from backend/.env. Switch Client projects to Synthetic demos.
---
# Five-minute technical walkthrough
## Minute 1 • Boundary and storage
Open /docs on the API and /settings in the UI. Explain how the token identifies the owner, how the API enforces roles and why the model never sees server credentials. Show which provider is active.
## Minute 2 • State and extraction
Open backend/flow.py and prompts.v2.json. Show how memory.py merges facts and conversation.py separates customer replies from the commercial calculation. Follow the stored question key through “Around 60”. Explain why null differs from false. Contrast the optional Groq path with local rules. Show the contradictory payment example and confirm that the output requires review.
## Minute 3 • Retrieval and classification
Open Evidence & sources, then inspect backend/rag.py. Explain the compact package chunks, cosine scores and fallback. Open AI evaluation as admin. Highlight one challenge miss. Classifier output is a hint and rules select the billable service.
## Minute 4 • Costs and versions
Change the product count to 20 under Requirements, save and recalculate. The extra product review flag should disappear. Reopen Proposal, generate another version and compare with the earlier download. Show the offer expiry guard.
## Minute 5 • Human controls
Review the demo lead in the dashboard. Change its stage to Under review. Explain why final acceptance needs a person, then show the test results and limits in the technical report.
> If either provider is pending, state that clearly. Never present a local rules result as a live Groq completion.
