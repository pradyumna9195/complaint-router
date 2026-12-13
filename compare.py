"""Reproduce the published test results and quantify the paired macro-F1 difference."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parent


def macro_f1(truth, prediction):
    matrix = np.bincount(4 * truth + prediction, minlength=16).reshape(4, 4)
    return (2 * matrix.diagonal() / (matrix.sum(axis=0) + matrix.sum(axis=1))).mean()


def compare(root, out):
    split = root / "data/test.jsonl"
    rows = [json.loads(line) for line in split.read_text().splitlines()]
    expected = json.loads((root / "artifacts/evaluation.json").read_text())
    labels = expected["labels"]
    truth = np.array([labels.index(r["product"]) for r in rows])
    strata = [np.flatnonzero(truth == i) for i in range(4)]
    if (len({r["id"] for r in rows}) != 400 or any(len(g) != 100 for g in strata)
            or any(not r["text"].strip() or not "2025-07-01" <= r["date"] < "2026-01-01" for r in rows)):
        raise ValueError("Frozen split failed ID, count, date, or narrative checks")
    predictions = {}
    for name in ("Naive Bayes", "Linear SVM"):
        metrics = expected["models"][name]
        model = joblib.load(root / "artifacts" / metrics["artifact"])
        pred = model.predict([r["text"] for r in rows])
        y = [r["product"] for r in rows]
        matrix = confusion_matrix(y, pred, labels=labels).tolist()
        report = classification_report(y, pred, labels=labels, output_dict=True, zero_division=0)
        if matrix != metrics["confusion_matrix"] or report != metrics["test"]:
            raise ValueError(f"{name} does not reproduce the published evaluation")
        predictions[name] = np.array([labels.index(p) for p in pred])

    nb, svm = predictions.values()
    rng = np.random.default_rng(441)
    deltas = []
    for _ in range(10_000):
        idx = np.concatenate([rng.choice(g, len(g), replace=True) for g in strata])
        deltas.append(macro_f1(truth[idx], svm[idx]) - macro_f1(truth[idx], nb[idx]))
    summary = {
        "test_sha256": hashlib.sha256(split.read_bytes()).hexdigest(),
        "models_match_published_reports_and_matrices": True,
        "n": len(rows), "replicates": len(deltas), "seed": 441,
        "method": "Paired percentile bootstrap within recorded product, SVM minus NB",
        "macro_f1_difference": float(macro_f1(truth, svm) - macro_f1(truth, nb)),
        "interval_95": np.percentile(deltas, [2.5, 97.5]).tolist(),
        "both_correct": int(((svm == truth) & (nb == truth)).sum()),
        "only_svm_correct": int(((svm == truth) & (nb != truth)).sum()),
        "only_nb_correct": int(((svm != truth) & (nb == truth)).sum()),
        "both_wrong": int(((svm != truth) & (nb != truth)).sum()),
    }
    out.mkdir(exist_ok=True, parents=True)
    with (out / "predictions.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["complaint_id", "reference", "naive_bayes", "linear_svm"])
        for row, n, s in zip(rows, nb, svm):
            w.writerow([row["id"], row["product"], labels[n], labels[s]])
    (out / "paired_comparison.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    compare(args.root, args.output or args.root / "artifacts")

