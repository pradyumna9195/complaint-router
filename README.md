# ComplaintRouter

A CS 441 prototype that suggests a category for an English-language consumer complaint. It covers credit cards, checking or savings accounts, mortgages, and debt collection. The app runs locally and uses classical scikit-learn models.

The intended user is a support employee reviewing an incoming complaint before routing it to a product team. The input is the narrative alone; the output is one of the four categories. Routing suggestions could reduce intake effort, but staff time savings and acceptance have not been measured.

## Run locally

From this folder, use Python 3.12. The repository includes the exact 400-record test split and both trained models from the reported run, so you can evaluate them or run the demo immediately after installing dependencies.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python train.py evaluate
python -m streamlit run app.py
```

Choose a fictional example or paste a redacted complaint. Open **Model results** to compare the two classifiers and see the confusion matrix.

To rebuild the splits and retrain from the official archives, install curl and run these commands in a separate checkout to preserve the reported run:

```sh
python -m pip install -r requirements-training.txt
python download.py
python prepare.py
python train.py fit
python train.py evaluate
```

## Data and evaluation

The [CFPB narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/) contains original records that were previously public in the operational complaint database. This is an operational source, not an ML benchmark. The group defines the task and evaluation sample. `download.py` caches ten archive bundles spanning the 2024–2025 collection window; `prepare.py` filters by receipt date and supported product.

- **Training:** calendar year 2024, configured for 5,000 per category (20,000 total).
- **Validation:** January–June 2025, configured for 500 per category (2,000 total).
- **Test:** July–December 2025, 100 per category sampled using seed 441.
- The consumer-selected product serves as the reference label. The model reads only the narrative; IDs, dates and product metadata are excluded from features. Preparation collapses whitespace, applies seeded English detection, requires at least ten alphabetic words after removing repeated-x redactions, and screens for repeat IDs, normalized exact matches and likely duplicates across accepted records in all splits. The 64-bit SimHash uses three-word phrases and a Hamming-distance threshold of three; this screening is approximate. Pools are sorted by complaint ID before seeded shuffling (441).
- Both models use the same word and two-word TF-IDF features. The pipeline tunes each model on validation macro-F1, saves the winner, then separately scores both models on the frozen test set.
- The pitch targets macro-F1 of at least 0.85 and recall of at least 0.80 for each class. The balanced test estimates performance across the four supported categories. Actual complaint frequencies and cases involving multiple or unsupported products can change results.

The versioned test split uses narratives published in the CFPB's public archive. Raw archives and the training and validation splits are not included in this checkout. The fitted Naive Bayes model confirms 5,000 training records per category; the configured validation size cannot be independently recounted without its local split. The app examples are fictional.

## Models and verified results

The baseline is `MultinomialNB`; the proposed approach is `LinearSVC`. Both use lowercase word unigrams and bigrams with TF-IDF, `min_df=2`, L2 normalization, and a tokenizer excluding repeated-x redaction tokens. The vocabulary and IDF are fitted on training data only. `train.py fit` searches vocabulary caps of 20,000 and 50,000 with NB smoothing `alpha` in {0.1, 0.5, 1.0}, or SVM `C` in {0.1, 1.0, 10.0}: six configurations per family. Selection uses validation macro-F1, including selection of the app's model, before held-out test evaluation.

| Model | Selected settings | Validation macro-F1 | Test accuracy | Test macro-F1 |
|---|---|---:|---:|---:|
| Naive Bayes | 50,000 features, alpha = 0.1 | 0.8535 | 0.875 | 0.8741 |
| Linear SVM | 50,000 features, C = 1.0 | 0.8911 | 0.920 | 0.9196 |

Linear SVM is the validation-selected model. Its test recall is 0.95 for checking or savings, 0.84 for credit card, 0.96 for debt collection and 0.93 for mortgage. It meets the stated macro-F1 and recall targets. `artifacts/selection.json` records the winning settings and scores; complete scores for every tuning configuration were not retained, so the independent effects of vocabulary size, bigrams and redaction handling cannot be established from the saved results.

`compare.py` reproduces both reports and confusion matrices using the saved models, then performs a paired percentile bootstrap within each recorded product: 400 test records, 10,000 replicates, seed 441. The SVM-minus-NB macro-F1 difference is **0.04543794984804328**, with 95% interval **[0.014902743896382473, 0.07737655196645285]**. The interval excludes zero, supporting an SVM advantage on this balanced test population. Both models are correct on 339 complaints; only SVM on 29; only NB on 11; neither on 21. The interval describes resampling of fixed-model predictions, not uncertainty from retraining or deployment shift.

## Manual label audit

Keshav completed an independent narrative-only review of 40 test complaints, without seeing the CFPB reference products or model predictions (review procedure confirmed by the team). The sample contains ten randomly selected complaints per category. `audit.py` reproduces the original sample and shuffled order using `random.Random(441)`, samples in the category order in `prepare.PRODUCTS`, and checks unique zero-based test row IDs and complaint IDs. All 40 narratives in both original sheets exactly match their frozen test records; the completed annotations were transferred unchanged to `audit/annotations.csv`.

| Recorded category | Reviewed | Matching | Different | Unclear |
|---|---:|---:|---:|---:|
| Checking or savings account | 10 | 10 | 0 | 0 |
| Credit card | 10 | 8 | 0 | 2 |
| Debt collection | 10 | 7 | 0 | 3 |
| Mortgage | 10 | 9 | 0 | 1 |
| **Total** | **40** | **34** | **0** | **6** |

Overall agreement is **34/40 = 85%**. Excluding the six unclear complaints, agreement is **34/34 = 100%**. That 100% applies only to the 34 classifiable complaints, not to the complete test dataset. Ten complaints were marked ambiguous, including the six that could not be confidently classified. This small post-evaluation review involves one reviewer and does not establish perfect label quality across the dataset, measure inter-reviewer agreement, or justify changing test labels. The frozen test set and model scores remain unchanged.

Reproduce the statistics with `python audit.py`; use `python audit.py --check` to verify the saved aggregate without writing it. See [audit/README.md](audit/README.md) for source-sheet checks and annotation provenance. No narratives are duplicated in the versioned annotation file.

## Reproduce the reported run without training

With the existing environment activated, run:

```sh
python train.py evaluate
python compare.py --output verification
python audit.py --check
python -m unittest discover -s tests -v
shasum -a 256 data/test.jsonl
git diff --check
```

The frozen test SHA-256 is `da353aef599e49a1d6439e0dfc0c1fdd8c15f42b5d4ae225d1b39cb1cd51de8b`. Evaluation regenerates the evaluation JSON from saved models; it does not fit them. `verification/` is ignored temporary output. Tests exercise all examples, custom input, empty/whitespace input, clearing stale output, displayed metrics, matrix order, and audit corruption checks.

## Files and limitations

| Location | Contents |
|---|---|
| `data/test.jsonl` | Frozen 400-record test set with IDs, dates, products and narratives |
| `data/raw/`, `data/train.jsonl`, `data/validation.jsonl` | Ignored collection/training files; absent in this checkout |
| `artifacts/*.joblib` | Two saved TF-IDF/classifier pipelines |
| `artifacts/selection.json`, `artifacts/evaluation.json` | Validation selection and held-out reports/matrices |
| `artifacts/paired_comparison.json`, `artifacts/predictions.csv` | Published paired comparison and per-record predictions |
| `audit/annotations.csv`, `artifacts/manual_audit_results.json` | Completed human annotations without narratives and verified aggregates |
| `submission/` | Existing report drafts/audit workbook, final status and report facts |

Only four English-language product categories are supported. The classifier always selects one and cannot reject unsupported products, detect language at inference, or resolve multiple products in one narrative. Recorded products can be ambiguous. Balanced sampling, approximate duplicate filtering and a single historical test period limit generalization; fairness, operational time savings and real-world routing effectiveness have not been evaluated. Use fictional or redacted input and review every suggestion.

[Code](https://github.com/pradyumna9195/complaint-router) and the [frozen test data](https://github.com/pradyumna9195/complaint-router/blob/main/data/test.jsonl) are publicly accessible. See [submission/FINAL_PROJECT_STATUS.md](submission/FINAL_PROJECT_STATUS.md) for remaining report/video/contribution tasks and [submission/REPORT_FACTS.md](submission/REPORT_FACTS.md) for verified facts in the course report order. The existing report drafts still need human finalization; no presentation slides or video were generated during this review.
