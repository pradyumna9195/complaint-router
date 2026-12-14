"""Build reproducible, chronological splits from CFPB exports."""
import csv
from collections import defaultdict
from hashlib import blake2b
from io import TextIOWrapper
import json
import random
import re
from zipfile import ZipFile

from download import RAW, ROOT

PRODUCTS = ("Checking or savings account", "Credit card", "Debt collection", "Mortgage")
SEED = 441
SPLITS = {"train": 5000, "validation": 500, "test": 100}
DATA = ROOT / "data"


def split_for(date):
    if "2024-01-01" <= date < "2025-01-01":
        return "train"
    if "2025-01-01" <= date < "2025-07-01":
        return "validation"
    if "2025-07-01" <= date < "2026-01-01":
        return "test"
    return None


def records():
    archives = sorted(RAW.glob("*.zip"))
    if len(archives) != 10:
        raise RuntimeError("Run download.py to obtain all 10 CFPB archive bundles.")
    csv.field_size_limit(10_000_000)
    for archive in archives:
        with ZipFile(archive) as bundle:
            names = [name for name in bundle.namelist() if name.lower().endswith(".csv")]
            if len(names) != 1:
                raise ValueError(f"Expected one CSV in {archive.name}")
            with TextIOWrapper(bundle.open(names[0]), encoding="utf-8-sig", newline="") as file:
                for row in csv.DictReader(file):
                    product = row["Product"]
                    date = row["Date received"]
                    split = split_for(date)
                    if product not in PRODUCTS or split is None:
                        continue
                    text = " ".join(row["Consumer complaint narrative"].split())
                    if text:
                        yield split, {"id": row["Complaint ID"], "date": date,
                                      "product": product, "text": text}
        print(f"Read {archive.name}", flush=True)


def fingerprint(words):
    # SimHash over adjacent three-word phrases.
    votes = [0] * 64
    for phrase in set(zip(words, words[1:], words[2:])):
        bits = int.from_bytes(blake2b(" ".join(phrase).encode(), digest_size=8).digest(), "big")
        for bit in range(64):
            votes[bit] += (1 if bits & (1 << bit) else -1)
    return sum(1 << bit for bit, vote in enumerate(votes) if vote > 0)


def prepare():
    from langdetect import DetectorFactory, LangDetectException, detect

    DetectorFactory.seed = SEED
    pools = defaultdict(list)
    for split, row in records():
        pools[split, row["product"]].append(row)
    rng = random.Random(SEED)
    exact = set()
    ids = set()
    buckets = defaultdict(set)
    summary = {}
    for split, limit in SPLITS.items():
        selected = []
        summary[split] = {}
        for product in PRODUCTS:
            pool = sorted(pools[split, product], key=lambda row: row["id"])
            rng.shuffle(pool)
            count = 0
            for row in pool:
                words = re.findall(r"[^\W\d_]+", row["text"].lower())
                words = [word for word in words if not re.fullmatch(r"x{2,}", word)]
                normalized = " ".join(words)
                if len(words) < 10 or normalized in exact or row["id"] in ids:
                    continue
                try:
                    if detect(normalized) != "en":
                        continue
                except LangDetectException:
                    continue
                signature = fingerprint(words)
                bands = [(i, (signature >> (16 * i)) & 65535) for i in range(4)]
                if any((signature ^ other).bit_count() <= 3
                       for band in bands for other in buckets[band]):
                    continue
                for band in bands:
                    buckets[band].add(signature)
                exact.add(normalized)
                ids.add(row["id"])
                selected.append(row)
                count += 1
                if count == limit:
                    break
            if count < limit:
                raise RuntimeError(f"{split}/{product}: only {count} eligible entries; need {limit}")
            summary[split][product] = count
            print(f"{split}: {product}: {count}/{len(pool)}", flush=True)
        path = DATA / f"{split}.jsonl"
        temp = path.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as file:
            for row in selected:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
        temp.replace(path)
    (DATA / "split_summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    prepare()
