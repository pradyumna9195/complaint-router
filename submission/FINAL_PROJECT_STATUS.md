# ComplaintRouter final project status

Reviewed December 13, 2026 for UIUC CS 441 Fall 2026. The local assignment specifies Sunday, December 13 at 11:59 PM; the team identifies the deadline as Central Time. **The technical project passes verification. The final course submission still requires human completion of the report, presentation video and contribution statements.** No retraining, split changes, test relabeling or fitted-model changes were made.

The working Git root for this review is `/Users/anishchauhan/UIUC/CS 441/Group Proj/complaint-router/complaint-router`. The surrounding directory contains a separate older checkout; it was preserved. Run commands and commit changes from this inner root.

## Assignment compliance

The local sources inspected were `CS 441 - Final Project Specification - FA26.docx` and `CS 441 - Final Project Report Template  - FA26.docx` in the workspace above the checkouts, plus the existing report draft. These source documents are not copied into this repository.

| Requirement | Status and evidence |
|---|---|
| Motivated ML application, intended user, inputs/outputs | Complete: README and draft describe support intake; narrative text maps to one of four product categories. Time savings are proposed, not measured. |
| Collection and annotation pipeline | Complete: `download.py`, `prepare.py`, original consumer-selected products, completed 40-record independent human audit and `audit.py`. |
| Group-curated final evaluation from a non-benchmark source | Complete: the group defines a four-product task and curates a chronological 400-record test from original CFPB operational records, not Kaggle/an ML benchmark. |
| Meaningful comparison of ML approaches | Complete: MultinomialNB versus LinearSVC with shared TF-IDF representation. |
| Variation of key design decisions | Grid implemented: two vocabulary caps and three model-specific hyperparameters per family, 12 configurations total. Winning settings/scores are saved; full historical tuning logs are unavailable. |
| Validation-based selection | Complete: `selection.json` and `train.py` select by validation macro-F1 before test evaluation; app uses that selection. |
| Quantitative final test results | Complete: both saved pipelines reproduce `evaluation.json`, including every class report and confusion matrix. |
| Statistical significance analysis | Complete: paired stratified percentile bootstrap, 10,000 replicates; SVM-minus-NB 95% interval excludes zero. |
| Valid code and data links | Public code and test-data pages opened successfully on December 13, 2026; links below. Local review changes still need a reviewed commit and human-controlled push. |
| Completed final report | **Pending human finalization.** Existing DOCX/PDF are drafts. The DOCX still says the audit is pending and lacks final video/contribution details. Use `REPORT_FACTS.md` to update it and export a matching final PDF. Neither draft was overwritten. |
| Presentation video, 5–6 minutes | **Unverified/missing URL.** Draft says pending. Humans must create the slides/video; the assignment prohibits AI generation of either. The specification also says not to exceed six minutes; use a 5–6 minute total. |
| Group contributions and acknowledgments | **Pending team confirmation.** Names/NetIDs and existing acknowledgments are in the draft. The user supplied a proposed contribution breakdown and roughly equal workload statement, preserved in `REPORT_FACTS.md`. Keshav's completed audit is confirmed; the full proposed breakdown and relative contributions still need team confirmation. |
| Gradescope submission | **Human action required:** one submission per group, add every member and assign graded report pages. |

## Verified results and model configurations

| Model | Selected parameters | Validation macro-F1 | Test accuracy | Test macro-F1 | Correct |
|---|---|---:|---:|---:|---:|
| Naive Bayes baseline | `max_features=50000`, `alpha=0.1` | 0.8534547138914395 | 0.875 | 0.8741335986396405 | 350/400 |
| Linear SVM proposed/selected | `max_features=50000`, `C=1.0` | 0.8910885054952519 | 0.920 | 0.9195715484876837 | 368/400 |

Fitted pipelines and `selection.json` agree on these settings. Both have 50,000 vocabulary features. TF-IDF uses lowercase word unigrams/bigrams, `min_df=2`, `norm='l2'`, `use_idf=True`, `smooth_idf=True`, `sublinear_tf=False`, and no stop-word list. The tokenizer accepts alphabetic tokens of at least two letters while excluding repeated-x redactions. No metadata is supplied to the classifiers. SVM uses L2 penalty, squared-hinge loss, one-vs-rest multiclass behavior, `random_state=441`, `dual='auto'`, `max_iter=1000` and `tol=0.0001`. NB uses learned class priors and `alpha=0.1`.

`train.py` searches caps {20,000, 50,000}, NB alpha {0.1, 0.5, 1.0}, SVM C {0.1, 1.0, 10.0}. It fits the vocabulary/IDF only on training data and ranks configurations on validation macro-F1. It saves a winner per family, then the higher-validation family for the app. The final test is not used for model selection. The grid and winning metadata are verified; complete per-configuration scores and training/validation files are unavailable in this checkout. No expensive rerun was performed to recover them.

Selected SVM test performance (100 complaints per recorded category):

| Category | Precision | Recall | F1 |
|---|---:|---:|---:|
| Checking or savings account | 0.8879 | 0.9500 | 0.9179 |
| Credit card | 0.9333 | 0.8400 | 0.8842 |
| Debt collection | 0.9057 | 0.9600 | 0.9320 |
| Mortgage | 0.9588 | 0.9300 | 0.9442 |

## Collection methodology

`download.py` discovers ten official ZIP bundles spanning the 2024–2025 window and caches them in `data/raw/`. `prepare.py` reads complaint ID, receipt date, consumer-selected product and narrative. It keeps the four supported products, collapses whitespace and uses seeded language detection for English. It requires at least ten alphabetic words after repeated-x redaction removal. It rejects duplicate IDs, normalized exact narrative duplicates, and approximate duplicates using 64-bit SimHash on three-word phrases with Hamming distance at most three. Screening is shared across previously accepted records in all splits and can miss paraphrases.

| Split | Receipt dates | Per-category quota | Total |
|---|---|---:|---:|
| Training | 2024-01-01 through 2024-12-31 | 5,000 | 20,000 |
| Validation | 2025-01-01 through 2025-06-30 | 500 | 2,000 |
| Test | 2025-07-01 through 2025-12-31 | 100 | 400 |

Pools are sorted by ID and shuffled with seed 441 before filtering to quotas. Training/validation sizes are the code's configured quotas; the fitted NB class counts independently confirm 5,000 training examples per category. The validation split is absent, so its count and historical tuning run cannot be independently recounted. All 400 frozen test records have unique complaint IDs, supported products, nonempty narratives and dates in the test window. Raw archives and training/validation splits are not included here. Reference products are source annotations; the group curated the task/splits and separately audited a sample, rather than manually labeling all records.

## Statistical comparison

`compare.py` reproduces both saved reports/matrices and resamples the same test indices for both classifiers, separately within each recorded product. This retains class balance and prediction pairing.

| Quantity | Verified value |
|---|---:|
| Test size | 400 |
| Replicates / seed | 10,000 / 441 |
| SVM minus NB macro-F1 | 0.04543794984804328 |
| 95% percentile interval | [0.014902743896382473, 0.07737655196645285] |
| Both correct | 339 |
| Only SVM correct | 29 |
| Only NB correct | 11 |
| Both incorrect | 21 |
| Saved reports and matrices reproduced | true |

The interval excludes zero, supporting an SVM advantage on this balanced historical sample. It does not quantify retraining variability, population drift, or changes in real product prevalence. No p-value was calculated or claimed.

## Completed manual audit

The team confirms Keshav reviewed narratives independently without original labels or model predictions. Seed 441 selects ten complaints per category and shuffles them together. The verifier reproduces the exact 40 row IDs and order, confirms all original/completed narratives against their original test lines, validates unique IDs and allowed annotation values, and checks exact annotation transfer and the supplied summary.

| Recorded category | Reviewed | Match | Different | Unclear |
|---|---:|---:|---:|---:|
| Checking or savings account | 10 | 10 | 0 | 0 |
| Credit card | 10 | 8 | 0 | 2 |
| Debt collection | 10 | 7 | 0 | 3 |
| Mortgage | 10 | 9 | 0 | 1 |
| Total | 40 | 34 | 0 | 6 |

Agreement is 85% (34/40) overall and 100% (34/34) **only among classifiable complaints**. Ten were ambiguous, including six unclear. Forty complaints and one reviewer do not establish perfect label quality across the test set or population. `audit/annotations.csv` preserves human labels, ambiguity and notes without repeating narratives; `artifacts/manual_audit_results.json` contains verified aggregates. Original root sheets/summary remain untouched and ignored locally. No annotation was generated or changed, and test references were not revised.

## Application and hygiene verification

Eight automated tests pass, including actual Streamlit interactions with all four fictional examples, custom input, empty/whitespace rejection with no call to prediction, removal of old output after clearing, saved metric display, category order in the matrix, validation-based selection, and audit corruption rejection. The app already handled these interactions correctly; the only UI change adds limitations for English, unsupported products and multi-product narratives.

`.gitignore` covers `.venv/`, Python caches, macOS system files, temporary `verification/`, local duplicate audit sheets/summary, `.env` files, AWS configuration, Streamlit secrets, and all `data/*` except the frozen test. The two intentionally tracked fitted models remain included. Existing tracked report drafts and blind workbook are preserved. No files were deleted, no commit/push was made and no credentials were found in the inspected tracked/intended source files.

## Known limitations and genuine remaining issues

- Four English-language products only; a single category is always returned, without rejection or inference-time language detection. Multi-product complaints can be ambiguous.
- Source labels are consumer-selected products rather than adjudicated routing ground truth. The single-reviewer, 40-record audit is limited and occurred after evaluation.
- Balanced, later-period test sampling is useful for equal-category comparison but does not represent actual intake prevalence. Approximate duplicate screening can miss paraphrases.
- No demonstrated operational time savings, fairness evaluation, staff acceptance measurement or production validation. The bootstrap uses fixed predictions.
- The historical training/validation files, archive manifest/checksums and complete tuning scores are not versioned here. Existing saved models/test scores are reproducible; a byte-identical retrain is not established. Direct dependencies are pinned, but there is no complete transitive lockfile.
- Final report audit text, public video link, confirmation of the user-supplied proposed contributions and final PDF remain human tasks. The user will add the video URL manually. The older draft data hyperlink using abbreviated commit `92fd19a` could not be opened by the web verifier; use the successfully opened test-data page below and confirm all final PDF hyperlinks manually.

## Reproduction commands and actual outcomes

Run from the working Git root. The existing `.venv` uses Python 3.12.10, scikit-learn 1.7.2, Streamlit 1.51.0, langdetect 1.0.9, joblib 1.6.0 and pandas 2.3.3. No installation or training is needed for these checks.

```sh
.venv/bin/python -m pip check
.venv/bin/python train.py evaluate
.venv/bin/python compare.py --output verification
.venv/bin/python audit.py --check \
  --completed manual_audit_completed.csv \
  --blind manual_audit.csv \
  --source-results manual_audit_results.json
.venv/bin/python -m unittest discover -s tests -v
shasum -a 256 data/test.jsonl
git diff --check
```

All completed successfully: dependencies consistent; NB/SVM macro-F1 0.8741335986396405/0.9195715484876837; comparison values above; 40-record source audit verified; eight tests passed; expected SHA-256 reproduced; diff whitespace check clean. `pip check` issued a cache-permission warning and AppTest issued expected bare-mode context warnings; neither failed. In a fresh clone without local original audit sheets, use `.venv/bin/python audit.py --check` instead of the source-sheet command. Run `.venv/bin/python audit.py` to regenerate the aggregate, then `--check` to validate it.

Frozen test SHA-256:

```text
da353aef599e49a1d6439e0dfc0c1fdd8c15f42b5d4ae225d1b39cb1cd51de8b
```

All pre-existing artifact hashes (both models, selection, evaluation, paired comparison, predictions) were compared before/after and remain unchanged. For a Git-based check of those tracked files:

```sh
git diff --exit-code -- data/test.jsonl artifacts/linear_svm.joblib \
  artifacts/naive_bayes.joblib artifacts/selection.json artifacts/evaluation.json \
  artifacts/paired_comparison.json artifacts/predictions.csv
```

To launch the demo: `.venv/bin/python -m streamlit run app.py`. To reconstruct data/train in a **separate checkout**, use Python 3.12, install `requirements.txt` and curl, then run `python download.py`, `python prepare.py`, `python train.py fit`, `python train.py evaluate`. Those rebuild commands were intentionally not executed during this review.

## Final submission checklist

- [x] Reproduce saved evaluation and statistical comparison without retraining.
- [x] Verify unchanged frozen test/model artifacts and completed human audit.
- [x] Verify app interactions and artifact displays; run eight regression tests.
- [x] Update README, preserve annotations and document reproducibility.
- [x] Inspect ignore rules and source hygiene; keep temporary/narrative duplicate files out of the intended commit.
- [ ] Review the local changes, then commit using the explicit file list; push only after human review.
- [ ] Update the report's pending audit paragraph using `REPORT_FACTS.md`, including 34/34 denominator and single-reviewer limitations.
- [ ] Confirm each member's contributions and whether they were roughly equal; complete acknowledgments, including assistance received.
- [ ] Humans create/finish the presentation slides and 5–6 minute video; add a publicly viewable URL and test it signed out.
- [ ] Finalize/export the report PDF; verify code, data, video hyperlinks and correspondence with the template.
- [ ] Submit once per group to Gradescope by December 13, 2026, 11:59 PM Central; add all members and mark the graded pages.

## Verified public links

- [Source code](https://github.com/pradyumna9195/complaint-router)
- [Frozen test data](https://github.com/pradyumna9195/complaint-router/blob/main/data/test.jsonl)
- [CFPB original narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/)
- [scikit-learn 1.7 documentation](https://scikit-learn.org/1.7/)

These pages were opened successfully during review. The unpublished review changes are local until the team reviews and pushes them.
