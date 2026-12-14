# Completed manual label audit

The team confirms that Keshav independently reviewed the narratives without seeing CFPB product labels or model predictions. The original blind sheet contains only `row_id`, `narrative` and blank annotation fields. Its structure supports that procedure; a script cannot independently establish what a reviewer saw. This was a post-evaluation audit, not a source of training labels or model selection.

`annotations.csv` preserves every completed `reviewer_label`, `ambiguous` value and `notes` string exactly. It adds the original complaint ID and omits narratives, which are already in `data/test.jsonl`. `row_id` is the **zero-based line index** in that frozen file, not a CFPB ID. Labels must be one of the four supported products or `Unclear`; ambiguity must be `Yes` or `No`. All six `Unclear` annotations are ambiguous.

Sampling uses a single `random.Random(441)` instance. For each category in `prepare.PRODUCTS` order (checking or savings, credit card, debt collection, mortgage), sample ten test row indices without replacement, then shuffle the combined 40 indices with that same generator. Both the membership and order exactly reproduce the original sheets.

From the repository root, with the existing environment:

```sh
.venv/bin/python audit.py
.venv/bin/python audit.py --check
```

The first command writes `artifacts/manual_audit_results.json`; the second checks it without changing it. They verify the frozen test hash, unique IDs, original record IDs, sample/order, allowed annotations, agreement counts and denominators. The output includes hashes of the test file and compact annotation file. It reports 34 matches, zero different, six unclear, ten ambiguous, 85% agreement overall and 100% only among the 34 classifiable complaints.

The original root files remain untouched locally and are ignored by Git to avoid committing additional narrative copies. When they are available, also run:

```sh
.venv/bin/python audit.py --check \
  --completed manual_audit_completed.csv \
  --blind manual_audit.csv \
  --source-results manual_audit_results.json
```

This checks all 40 narratives in each original CSV against the original test text, verifies lossless transfer of every completed annotation, checks blank fields in the blind sheet and compares the original supplied summary exactly. The original sheets are not needed to reproduce aggregate statistics from a fresh clone. There is no automatic annotation generation or test relabeling.

Original source hashes recorded during verification on December 13, 2026:

| Local source | SHA-256 |
|---|---|
| `manual_audit.csv` | `0899ef1425038e219086198914a1475ca3a4485f60e3c40fccf3e5e7e7e0e19c` |
| `manual_audit_completed.csv` | `7bccf995b76b51fa6ac3bb230ed3c963e5747bfcfd5ad47e08c4e8be834280aa` |
| `manual_audit_results.json` | `0462068d56dd324dd671e452a65976303bff073d37a5921b04b137865d0f2f2e` |

Only 40 complaints and one reviewer were involved. Agreement with consumer-selected products is not proof of perfect labels in the 400-record test set or the source population. Four classifiable complaints remained ambiguous; six lacked enough information for confident classification. The existing tracked `submission/Blind-label-audit.xlsx` is preserved as an earlier blind worksheet, not used as completed annotation evidence.
