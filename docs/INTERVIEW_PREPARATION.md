# ScopeAI interview preparation

Start with the motorcycle shop. Ask the interviewer which part of the proposed total they would trust. The important distinction is between a known minimum and a confirmed project price.

1. **Why this project?** A customer can pick a small website and describe a store. Public package limits make that mismatch testable without internal records.
2. **How could Cynbit benefit?** Sales could see missing facts before the first call. Measure staff minutes and price corrections in a pilot.
3. **What did you verify?** I reviewed the public service, product, contact and pricing pages. Internal volumes and processes are still hypotheses.
4. **Why Groq?** Its SDK supports hosted instruction models and JSON responses. This avoids hosting a large generation model in the API. Live response quality still needs measurement.
5. **Why MongoDB Atlas?** Nested scope data changes as projects develop. Documents keep a version together and async PyMongo lets the server wait for network I/O.
6. **Why use RAG?** A model might remember old terms. Retrieval supplies relevant, dated service descriptions with source links.
7. **What is an embedding?** A numeric representation of text. Similar directions can connect phrases such as online purchases and shopping carts.
8. **What does FAISS do?** It searches vectors. Flat inner product gives an exact ranking for the small index. Normalisation makes the result cosine similarity.
9. **How does TF-IDF work?** Frequent local words gain weight while words found in most documents lose weight. This helps match distinctive terms like CMS.
10. **Why hybrid retrieval?** Lexical matches preserve exact terms. Embeddings can match paraphrases. The 60/40 blend is an initial choice to validate.
11. **Why logistic regression?** It learns weights for text features and uses them to score classes. It is cheap and offers probabilities that can support abstention.
12. **Why compare a linear SVM?** It learns separating margins on the same sparse features. That comparison tests whether the classifier choice matters.
13. **Why keep an ML model next to an LLM?** The classifier provides a reproducible intent signal without an API call. Explicit requirements can overrule it.
14. **How do you prevent leakage?** Keep variants of a scenario in the same split. Separate manual examples check new wording. Shared frames still bias results.
15. **What is macro F1?** Compute the harmonic mean of precision and recall for each class, then average classes equally. It exposes weak categories.
16. **How good is the model?** It got 12 of 18 challenge cases right. Macro F1 was 0.60. Both vague inputs were misclassified. Real-world accuracy is unknown.
17. **How does LangGraph work?** A state object passes through functions. Conditional edges select clarification, review or an outline after pricing.
18. **Where is memory?** The database stores messages, structured scope and the last question key. A follow-up such as “60” can update product count.
19. **Why distinguish false and null?** A client who refuses payments has answered. A client who says nothing may need a question.
20. **How are documents read?** PyMuPDF reads pages with page tags. DOCX extraction includes tables. Image-only pages try local OCR and can fail visibly.
21. **What limits hallucinations?** Typed responses, source snippets and explicit rule checks. Only the catalogue supplies commercial amounts.
22. **How do you handle prompt injection?** Mark untrusted text as data, constrain outputs and deny the model tools for pricing or database writes. One passing fixture cannot establish immunity.
23. **What happens when Groq fails?** A 429 stops the turn and exposes Retry-After. Other transient failures allow one backoff retry. The UI keeps the draft and reuses its request identifier. With no key, the labelled offline path uses rules from the start.
24. **How do you calculate the proposal?** Add the regular base and known extras. Keep unpriced items open. Multiply integer rupees by milestone percentages to obtain paise.
25. **Why is ₹27,998 insufficient to promise delivery?** It assumes an available offer and excludes setup for 25 extra products, taxes and outside charges.
26. **How is access enforced?** Argon2 protects passwords. A signed expiring token identifies the user. The API checks ownership or the stored admin role.
27. **How do you preserve revisions?** Each generate action takes a snapshot with its own ID. Editing the current scope requires a new draft for approval.
28. **How would you scale?** Move parsing to isolated workers, paginate in the database, cache model weights, share quotas and coordinate catalogue changes across replicas.
29. **What is still risky?** Short or mixed-language messages, concurrent edits, provider data handling, expiring guest access and stale catalogue terms require additional work.
30. **What would you measure next?** Use permissioned examples labelled by two reviewers. Measure field precision, recall, claim support, time to reviewed brief and budget surprises. Track disagreements separately.

See DEMO_SCRIPT.md for both timed walkthroughs.

## Questions about the consultation workflow

**Why did a dental enquiry lose the industry?** The question mark classified the whole turn as informational. Declarations and questions now coexist. The graph merges supported facts and answers the client separately.

**How would you audit a price correction?** Compare requirement snapshots, the current estimate and historical proposal IDs. Changing a mandatory item to optional removes its minimum from milestones. The estimate lists it separately.

**How would you measure reliability?** Separate provider attempts, validated answers, saved turns and commercial correctness. A successful HTTP response alone says little about extraction accuracy. Test unseen client briefs before making a quality claim.
