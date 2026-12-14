# ComplaintRouter verified report facts

Technical facts checked on December 13, 2026, organized in the order of the local CS 441 Fall 2026 report template. This supports human finalization of the existing report; it is not a completed submission or a slide/video script. Results below come from code, fitted models, saved artifacts and the completed audit. Missing information is marked explicitly.

## 1. Problem Description

**Motivation and use case.** A support employee receives an English-language consumer complaint and needs to route it to the appropriate product team. ComplaintRouter suggests a category from the narrative for the employee to review. Terms such as payment and account overlap across financial products, making this a useful text classification task. Reduced intake effort is a proposed benefit, not an experimentally measured outcome.

**Inputs and outputs.** The raw input is a single complaint narrative. The output is exactly one of `Checking or savings account`, `Credit card`, `Debt collection`, `Mortgage`. Models do not consume product metadata, company, issue fields, receipt dates or IDs. Inference does not reject unsupported topics or detect non-English input. Human review remains necessary.

The app's fictional mortgage example describes an increased monthly payment after an escrow recalculation; the selected saved model returns `Mortgage`. All four built-in examples return their intended category in the automated app test. This is a functional demo result, not an additional evaluation dataset.

## 2. ML Approach

| Role | Model and rationale | Grid implemented in `train.py` | Saved winner |
|---|---|---|---|
| Baseline | MultinomialNB: simple classifier for sparse nonnegative text features | alpha {0.1, 0.5, 1.0} × vocabulary cap {20,000, 50,000} | alpha 0.1, cap 50,000 |
| Proposed | LinearSVC: linear margin classifier that combines overlapping lexical evidence | C {0.1, 1.0, 10.0} × same caps | C 1.0, cap 50,000 |

Both models use a scikit-learn pipeline containing `TfidfVectorizer` and the classifier. Features are lowercase word unigrams/bigrams, `min_df=2`, L2 normalization, smoothed IDF, ordinary term frequency (`sublinear_tf=False`), and no stop-word list. The token pattern is `(?u)\b(?!x{2,}\b)[a-zA-Z]{2,}\b`, excluding repeated-x redaction placeholders. Both fitted vocabularies contain 50,000 entries. Vocabulary/IDF are fitted on training narratives and reused on validation, test and app input.

SVM fitted settings include L2 penalty, squared-hinge loss, one-vs-rest multiclass handling, `random_state=441`, `dual='auto'`, `max_iter=1000`, `tol=0.0001`. NB uses `alpha=0.1` and empirical class priors. The fitted NB class counts are 5,000 per category.

`train.py` chooses the highest validation macro-F1 configuration per family, saves both pipelines, then selects the family with higher validation macro-F1. `selection.json` selects Linear SVM; `app.py` uses that file, not test scores. Six configurations per family are implemented. **Full historical tuning logs are missing**: saved winners and scores are available, not a table of all 12 validation outcomes. No retraining was performed to reconstruct them.

**Design evidence and limits.** Sharing the feature representation enables a controlled classifier comparison. There is no saved unigram-only, redaction-removal or vocabulary-size ablation table; do not attribute the gain to any individual feature decision or claim an unmeasured innovation.

## 3. Data

**Source and collection.** [CFPB's original narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/) is an operational complaint source, not an ML benchmark. `download.py` discovers ten official ZIP bundles spanning the 2024–2025 collection window. The group defines the four-category problem, receipt-date periods, filtering and sampling. Each retained record contains `id`, `date`, `product`, `text`; the source consumer-selected product supplies the reference label. The group did not independently label all 22,400 configured records.

**Curation.** `prepare.py` keeps the four products, collapses whitespace, removes repeated-x placeholders from the filtering representation, requires at least ten alphabetic words and applies English detection with seed 441. It sorts pools by complaint ID, uses seeded shuffling, and rejects repeat IDs and normalized exact narratives across previously accepted records in all splits. Near-duplicate screening uses 64-bit SimHash over three-word phrases, four 16-bit bands and Hamming distance ≤3. This cannot guarantee removal of all paraphrases.

| Split | Receipt period | Records per category | Total | Evidence |
|---|---|---:|---:|---|
| Training | Calendar 2024 | 5,000 | 20,000 | Configured quota; NB fitted class counts confirm training counts |
| Validation | January–June 2025 | 500 | 2,000 | Configured quota; local file absent, count not independently recounted |
| Test | July–December 2025 | 100 | 400 | Frozen records directly verified |

Training precedes validation, which precedes test. The frozen test has 400 unique complaint IDs, 100 per category, nonempty narratives and valid receipt dates. The public file is [data/test.jsonl](https://github.com/pradyumna9195/complaint-router/blob/main/data/test.jsonl). Its SHA-256 is `da353aef599e49a1d6439e0dfc0c1fdd8c15f42b5d4ae225d1b39cb1cd51de8b`. Training/validation files, raw archives and original archive hashes are absent from the checkout. Describe collection/split counts with this evidence distinction; do not claim a new collection or retrain during review.

**Completed annotation audit.** Team-confirmed procedure: Keshav independently assigned labels from narratives without seeing reference labels or model predictions. Ten test complaints per recorded category were sampled using a single `random.Random(441)` in `prepare.PRODUCTS` order, followed by shuffling the combined sample. The exact sample/order is reproduced. Every original and completed narrative matches its test record; all row IDs are unique and annotations valid. Completed human labels, ambiguity flags and notes are preserved unchanged in `audit/annotations.csv`, without duplicating narratives.

| Recorded category | Reviewed | Matching | Different | Unclear |
|---|---:|---:|---:|---:|
| Checking or savings account | 10 | 10 | 0 | 0 |
| Credit card | 10 | 8 | 0 | 2 |
| Debt collection | 10 | 7 | 0 | 3 |
| Mortgage | 10 | 9 | 0 | 1 |
| Total | 40 | 34 | 0 | 6 |

Overall agreement is **85% (34/40)**. Excluding unclear cases it is **100% (34/34)**, which applies only to those 34 classifiable complaints. **Ten ambiguous complaints include the six unclear cases.** The sample is small and has one reviewer; it does not establish perfect test-set/population label quality or inter-reviewer reliability. The audit occurred after evaluation, did not influence model selection and did not change frozen references or test metrics. A script confirms sheet structure and contents, but cannot independently establish reviewer blinding beyond team testimony.

## 4. Experiments and Analysis

**Metrics.** Accuracy measures agreement with recorded CFPB product labels; macro-F1 weights each class equally. Reports, class precision/recall/F1 and confusion matrices are in `artifacts/evaluation.json`. All test values below were reproduced from the saved models without training.

| Model | Validation macro-F1 | Test accuracy | Test macro-F1 | Correct / 400 |
|---|---:|---:|---:|---:|
| Naive Bayes | 0.8534547138914395 | 0.875 | 0.8741335986396405 | 350 |
| Linear SVM | 0.8910885054952519 | 0.920 | 0.9195715484876837 | 368 |

SVM category results:

| Category | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| Checking or savings account | 0.8879 | 0.9500 | 0.9179 | 100 |
| Credit card | 0.9333 | 0.8400 | 0.8842 | 100 |
| Debt collection | 0.9057 | 0.9600 | 0.9320 | 100 |
| Mortgage | 0.9588 | 0.9300 | 0.9442 | 100 |

SVM confusion matrix: rows are recorded products, columns predictions, in the same order used by `prepare.PRODUCTS` and the app:

| Recorded \ Predicted | Checking/savings | Credit card | Debt collection | Mortgage |
|---|---:|---:|---:|---:|
| Checking/savings | 95 | 2 | 3 | 0 |
| Credit card | 8 | 84 | 5 | 3 |
| Debt collection | 1 | 2 | 96 | 1 |
| Mortgage | 3 | 2 | 2 | 93 |

**Statistical comparison.** Paired percentile bootstrap within recorded product, fixed model predictions, 10,000 replicates, seed 441, test size 400. SVM minus NB macro-F1 = **0.04543794984804328**; 95% interval = **[0.014902743896382473, 0.07737655196645285]**. Both correct: 339; only SVM: 29; only NB: 11; both wrong: 21. The regenerated comparison matches `artifacts/paired_comparison.json` and the per-record predictions; `models_match_published_reports_and_matrices` is true. No p-value was produced.

**Supported conclusions.** The 95% interval excludes zero, supporting SVM's advantage for this balanced test population. SVM meets the draft's target macro-F1 ≥0.85 and every-class recall ≥0.80; credit card recall is lowest at 0.84, with eight credit-card complaints predicted as checking/savings. NB does not meet the credit-card recall target (0.76). Interpretation is limited by source-label ambiguity, historical balanced sampling and approximate duplicate filtering. The interval does not capture retraining variation or deployment shift. No time-savings, fairness, live-intake or user-study results exist in the inspected repository.

**Reproduce without training:**

```sh
.venv/bin/python train.py evaluate
.venv/bin/python compare.py --output verification
.venv/bin/python audit.py --check
.venv/bin/python -m unittest discover -s tests -v
shasum -a 256 data/test.jsonl
git diff --check
```

These checks pass; all pre-existing artifact/test hashes remain unchanged. To regenerate audit aggregates use `.venv/bin/python audit.py`. Optional original-sheet checks and source hashes are documented in `audit/README.md`. `verification/` is ignored temporary output. No full tuning rerun, new model training, or frozen-dataset modification occurred.

## 5. Video status

**Missing/unverified:** a publicly viewable video URL. The existing draft says “Pending — team-recorded video URL.” No video deliverable was found in the repository. Humans must make the slides and video: the local assignment explicitly prohibits AI generation of either. Aim for 5–6 minutes total, including any demo, and check signed-out viewing before adding the URL to the final report.

## 6. Acknowledgments and Attribution

**Valid public source links:**

- [Project code](https://github.com/pradyumna9195/complaint-router)
- [Frozen evaluation data](https://github.com/pradyumna9195/complaint-router/blob/main/data/test.jsonl)
- [CFPB narrative archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/)
- [scikit-learn 1.7 documentation](https://scikit-learn.org/1.7/)

All four pages opened successfully during this review. The draft's abbreviated-commit data link could not be opened by the verifier; use the verified data page above and inspect final PDF links. Review changes are still local, so a human-reviewed push is needed to publish them. CFPB supplies original public records/reference products; scikit-learn supplies TF-IDF/classifiers/metrics. The existing draft acknowledges OpenAI Codex assistance with evaluation verification, bootstrap comparison, audit-sheet preparation and report drafting. This final review additionally used Codex for audit verification, regression tests, documentation and a limitation notice. Humans supplied the completed audit judgments; AI did not generate or change those annotations, slides or video in this review.

Names/NetIDs are transcribed from the existing draft, not independently confirmed account identities:

| Draft group member | Draft NetID | Confirmed contribution information |
|---|---|---|
| Keshav Soni | krsoni2 | Team confirms Keshav completed the independent 40-complaint label audit |
| Pradyumna Wagholikar | phw5 | Proposed responsibilities supplied below; team confirmation required |
| Anish Chauhan | aac18 | Proposed responsibilities supplied below; team confirmation required |

**User-supplied proposed contributions — pending team confirmation before submission.** These statements are supplied by the user, not inferred from repository history or independently verified technical results.

**Anish Chauhan**

- Streamlit application development and model integration.
- Model evaluation and statistical significance analysis.
- Local reproducibility verification and application testing.
- Manual audit coordination and agreement analysis.
- Final report preparation and project documentation.

**Pradyumna Wagholikar**

- CFPB data collection and extraction pipeline.
- Data cleaning, language filtering and duplicate detection.
- Chronological training, validation and test dataset preparation.
- Dataset reproducibility and GitHub repository management.
- Data methodology documentation.

**Keshav Soni**

- TF-IDF feature extraction and preprocessing.
- Naive Bayes and Linear SVM implementation and training.
- Hyperparameter tuning and validation-based model selection.
- Manual annotation and label quality assessment of 40 test complaints.
- Experimental results interpretation and documentation.

**Shared contributions, proposed:** all three members contributed to project planning, problem formulation, methodological discussions, results interpretation and final submission preparation.

**Contribution equality, proposed:** the workload distribution was roughly equal, with each member primarily responsible for different components. This equality statement and the full breakdown must remain pending until confirmed by the team.

**Remaining human confirmation:** approve or correct the proposed contributions and equality statement, and confirm any additional external resources/assistance. The local template requires this statement; it also requires adding all group members on Gradescope and selecting graded pages. Existing DOCX/PDF drafts were preserved and still require updating with the completed audit, video and confirmed contributions. The public video URL remains pending and will be added manually by the user.
