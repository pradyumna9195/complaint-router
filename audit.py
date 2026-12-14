"""Verify the completed human label audit against the unchanged frozen test set."""
import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

from prepare import PRODUCTS, ROOT, SEED

TEST_SHA256 = "da353aef599e49a1d6439e0dfc0c1fdd8c15f42b5d4ae225d1b39cb1cd51de8b"
SOURCE_FIELDS = ["row_id", "narrative", "reviewer_label", "ambiguous", "notes"]
ANNOTATION_FIELDS = ["row_id", "complaint_id", "reviewer_label", "ambiguous", "notes"]


def read_csv(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != fields:
            raise ValueError(f"{path}: expected columns {fields}")
        rows = list(reader)
    if any(set(row) != set(fields) or any(v is None for v in row.values()) for row in rows):
        raise ValueError(f"{path}: malformed CSV row")
    return rows


def sample_ids(test):
    """Reproduce the original blind sheet, including its shuffled row order."""
    rng = random.Random(SEED)
    chosen = []
    for product in PRODUCTS:
        chosen.extend(rng.sample([i for i, row in enumerate(test)
                                  if row["product"] == product], 10))
    rng.shuffle(chosen)
    return [str(i) for i in chosen]


def validate_ids(rows, expected, description):
    ids = [row["row_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{description}: duplicate row IDs")
    if ids != expected:
        raise ValueError(f"{description}: row IDs/order do not reproduce the seed-441 sample")


def verify(root=ROOT, completed=None, blind=None, source_results=None):
    split = root / "data/test.jsonl"
    if hashlib.sha256(split.read_bytes()).hexdigest() != TEST_SHA256:
        raise ValueError("Frozen test SHA-256 changed; do not repair or relabel the test set")
    test = [json.loads(line) for line in split.read_text(encoding="utf-8").splitlines()]
    if (len(test) != 400 or len({row["id"] for row in test}) != 400
            or any(sum(row["product"] == p for row in test) != 100 for p in PRODUCTS)):
        raise ValueError("Expected 400 unique test records, 100 per category")
    expected_ids = sample_ids(test)
    annotations_path = root / "audit/annotations.csv"
    annotations = read_csv(annotations_path, ANNOTATION_FIELDS)
    validate_ids(annotations, expected_ids, "Annotations")

    per_category = {p: {"total": 0, "match": 0, "unclear": 0} for p in PRODUCTS}
    matching = unclear = ambiguous = 0
    disagreements = []
    for row in annotations:
        record = test[int(row["row_id"])]
        if row["complaint_id"] != record["id"]:
            raise ValueError(f"Complaint ID mismatch at row {row['row_id']}")
        if row["reviewer_label"] not in (*PRODUCTS, "Unclear"):
            raise ValueError(f"Invalid reviewer label at row {row['row_id']}")
        if row["ambiguous"] not in ("Yes", "No"):
            raise ValueError(f"Invalid ambiguity annotation at row {row['row_id']}")
        if row["reviewer_label"] == "Unclear" and row["ambiguous"] != "Yes":
            raise ValueError(f"Unclear complaint must be ambiguous at row {row['row_id']}")
        category = per_category[record["product"]]
        category["total"] += 1
        ambiguous += row["ambiguous"] == "Yes"
        if row["reviewer_label"] == "Unclear":
            unclear += 1
            category["unclear"] += 1
        elif row["reviewer_label"] == record["product"]:
            matching += 1
            category["match"] += 1
        else:
            disagreements.append({"row_id": row["row_id"], "complaint_id": record["id"],
                                  "reference": record["product"],
                                  "reviewer_label": row["reviewer_label"]})

    # Optional source checks prove narrative identity and lossless annotation transfer.
    for path, is_blind in ((completed, False), (blind, True)):
        if path is None:
            continue
        source = read_csv(path, SOURCE_FIELDS)
        validate_ids(source, expected_ids, str(path))
        for row, annotation in zip(source, annotations):
            if row["narrative"] != test[int(row["row_id"])]["text"]:
                raise ValueError(f"Narrative mismatch in {path} at row {row['row_id']}")
            for field in ("reviewer_label", "ambiguous", "notes"):
                expected = "" if is_blind else annotation[field]
                if row[field] != expected:
                    raise ValueError(f"{field} mismatch in {path} at row {row['row_id']}")

    total = len(annotations)
    result = {
        "total_reviewed": total, "matching_labels": matching,
        "different_labels": len(disagreements), "unclear": unclear, "ambiguous": ambiguous,
        "overall_agreement": matching / total,
        "agreement_excluding_unclear": matching / (total - unclear) if total > unclear else None,
        "per_category": per_category, "disagreements": disagreements,
    }
    if source_results is not None:
        supplied = json.loads(source_results.read_text(encoding="utf-8"))
        if supplied != result:
            raise ValueError("Recomputed statistics differ from the supplied human audit summary")
    result.update({
        "test_sha256": TEST_SHA256,
        "annotations_sha256": hashlib.sha256(annotations_path.read_bytes()).hexdigest(),
        "classifiable": total - unclear,
        "sampling": {"seed": SEED, "per_category": 10,
                     "method": "random.Random: sample within PRODUCTS order, then shuffle",
                     "row_id_convention": "zero-based line index in data/test.jsonl"},
    })
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--completed", type=Path, help="Original completed sheet, for narrative/annotation checks")
    parser.add_argument("--blind", type=Path, help="Original unannotated sheet, for narrative/blinding checks")
    parser.add_argument("--source-results", type=Path, help="Original aggregate JSON to compare exactly")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true", help="Check the saved result without overwriting it")
    args = parser.parse_args()
    try:
        summary = verify(args.root, args.completed, args.blind, args.source_results)
        output = args.output or args.root / "artifacts/manual_audit_results.json"
        if args.check:
            if json.loads(output.read_text(encoding="utf-8")) != summary:
                raise ValueError(f"Saved audit results do not match: {output}")
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Audit verification failed: {error}\n")
    print(json.dumps(summary, indent=2))
