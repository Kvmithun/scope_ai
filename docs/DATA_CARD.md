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