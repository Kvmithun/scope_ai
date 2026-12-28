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