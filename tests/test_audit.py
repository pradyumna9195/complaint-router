"""Regression and corruption checks for the frozen human audit."""
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from audit import ANNOTATION_FIELDS, ROOT, SOURCE_FIELDS, read_csv, verify


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("data/test.jsonl", "audit/annotations.csv"):
            dest = self.root / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
        self.rows = read_csv(self.root / "audit/annotations.csv", ANNOTATION_FIELDS)

    def write_rows(self, rows, path=None, fields=ANNOTATION_FIELDS):
        with (path or self.root / "audit/annotations.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_published_totals_and_saved_result(self):
        summary = verify(self.root)
        self.assertEqual([summary[k] for k in ("total_reviewed", "matching_labels",
                         "different_labels", "unclear", "ambiguous", "classifiable")],
                         [40, 34, 0, 6, 10, 34])
        self.assertEqual(summary["overall_agreement"], 0.85)
        self.assertEqual(summary["agreement_excluding_unclear"], 1.0)
        self.assertEqual(summary, json.loads((ROOT / "artifacts/manual_audit_results.json").read_text()))

    def test_rejects_corrupt_annotations(self):
        cases = [(1, "row_id", self.rows[0]["row_id"], "duplicate row IDs"),
                 (0, "row_id", "0", "sample"),
                 (0, "complaint_id", "wrong-id", "Complaint ID mismatch"),
                 (0, "reviewer_label", "Other", "Invalid reviewer label"),
                 (0, "ambiguous", "Maybe", "Invalid ambiguity"),
                 (0, "reviewer_label", "Unclear", "must be ambiguous")]
        for index, field, value, message in cases:
            with self.subTest(field=field, value=value):
                changed = [dict(row) for row in self.rows]
                changed[index][field] = value
                self.write_rows(changed)
                with self.assertRaisesRegex(ValueError, message):
                    verify(self.root)

    def test_rejects_changed_test_bytes(self):
        with (self.root / "data/test.jsonl").open("a") as file:
            file.write("\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 changed"):
            verify(self.root)

    def test_original_sheet_identity_and_lossless_annotations(self):
        test = [json.loads(line) for line in (self.root / "data/test.jsonl").read_text().splitlines()]
        source = [{"row_id": row["row_id"], "narrative": test[int(row["row_id"])]["text"],
                   **{k: row[k] for k in ("reviewer_label", "ambiguous", "notes")}}
                  for row in self.rows]
        path = self.root / "completed.csv"
        self.write_rows(source, path, SOURCE_FIELDS)
        self.assertEqual(verify(self.root, completed=path), verify(self.root))
        source[0]["narrative"] += " altered"
        self.write_rows(source, path, SOURCE_FIELDS)
        with self.assertRaisesRegex(ValueError, "Narrative mismatch"):
            verify(self.root, completed=path)
        source[0]["narrative"] = test[int(source[0]["row_id"])]["text"]
        source[0]["notes"] += " altered"
        self.write_rows(source, path, SOURCE_FIELDS)
        with self.assertRaisesRegex(ValueError, "notes mismatch"):
            verify(self.root, completed=path)

    def test_blind_sheet_and_source_summary(self):
        test = [json.loads(line) for line in (self.root / "data/test.jsonl").read_text().splitlines()]
        source = [{"row_id": row["row_id"], "narrative": test[int(row["row_id"])]["text"],
                   "reviewer_label": "", "ambiguous": "", "notes": ""} for row in self.rows]
        path = self.root / "blind.csv"
        self.write_rows(source, path, SOURCE_FIELDS)
        self.assertEqual(verify(self.root, blind=path), verify(self.root))
        source[0]["reviewer_label"] = self.rows[0]["reviewer_label"]
        self.write_rows(source, path, SOURCE_FIELDS)
        with self.assertRaisesRegex(ValueError, "reviewer_label mismatch"):
            verify(self.root, blind=path)
        path = self.root / "wrong-summary.json"
        path.write_text('{}')
        with self.assertRaisesRegex(ValueError, "statistics differ"):
            verify(self.root, source_results=path)


if __name__ == "__main__":
    unittest.main()
