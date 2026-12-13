"""Tune on validation, freeze the demo selection, and report held-out performance."""
import argparse
import json

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from prepare import DATA, PRODUCTS, ROOT, SEED

ARTIFACTS = ROOT / "artifacts"


def load(split):
    with (DATA / f"{split}.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    return [r["text"] for r in rows], [r["product"] for r in rows]


def fit():
    train_text, train_labels = load("train")
    val_text, val_labels = load("validation")
    ARTIFACTS.mkdir(exist_ok=True)
    results = {}
    for name, factory, values in [
        ("Naive Bayes", lambda alpha: MultinomialNB(alpha=alpha), [0.1, 0.5, 1.0]),
        ("Linear SVM", lambda c: LinearSVC(C=c, random_state=SEED), [0.1, 1.0, 10.0]),
    ]:
        best_score = -1
        for limit in (20_000, 50_000):
            features = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=limit,
                                       token_pattern=r"(?u)\b(?!x{2,}\b)[a-zA-Z]{2,}\b")
            x_train = features.fit_transform(train_text)
            x_val = features.transform(val_text)
            for value in values:
                classifier = factory(value).fit(x_train, train_labels)
                score = f1_score(val_labels, classifier.predict(x_val), average="macro")
                if score > best_score:
                    best_score = score
                    best_model = Pipeline([("tfidf", features), ("classifier", classifier)])
                    params = {"max_features": limit,
                              "alpha" if name == "Naive Bayes" else "C": value}
        filename = "naive_bayes.joblib" if name == "Naive Bayes" else "linear_svm.joblib"
        joblib.dump(best_model, ARTIFACTS / filename)
        results[name] = {"artifact": filename, "validation_macro_f1": best_score,
                         "parameters": params}
    winner = max(results, key=lambda name: results[name]["validation_macro_f1"])
    result = {"selected_model": winner, "models": results}
    (ARTIFACTS / "selection.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


def evaluate():
    result = json.loads((ARTIFACTS / "selection.json").read_text())
    texts, labels = load("test")
    result["labels"] = PRODUCTS
    result["test_size"] = len(labels)
    for metrics in result["models"].values():
        model = joblib.load(ARTIFACTS / metrics["artifact"])
        prediction = model.predict(texts)
        metrics["test"] = classification_report(labels, prediction, labels=PRODUCTS,
                                                output_dict=True, zero_division=0)
        metrics["confusion_matrix"] = confusion_matrix(labels, prediction, labels=PRODUCTS).tolist()
    (ARTIFACTS / "evaluation.json").write_text(json.dumps(result, indent=2) + "\n")
    for name, metrics in result["models"].items():
        print(f"{name}: test macro-F1 {metrics['test']['macro avg']['f1-score']:.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("fit", "evaluate"))
    if parser.parse_args().stage == "fit":
        fit()
    else:
        evaluate()
