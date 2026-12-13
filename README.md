# ComplaintRouter

A CS 441 prototype that suggests a category for an English-language consumer complaint. It covers credit cards, checking or savings accounts, mortgages, and debt collection. The app runs locally and uses classical scikit-learn models.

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
python download.py
python prepare.py
python train.py fit
python train.py evaluate
```

## Data and evaluation

The [CFPB narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/) contains original records that were previously public in the operational complaint database. The current live export omits the narratives. The download script caches the ten archive bundles covering 2024 and 2025.

- **Training:** calendar year 2024, 5,000 per category.
- **Validation:** January–June 2025, 500 per category.
- **Test:** July–December 2025, 100 per category sampled using seed 441.
- The consumer-selected product serves as the reference label. The model reads only the narrative. Preparation applies automatic English detection, removes narratives under ten words, and screens for repeat IDs, normalized exact matches and likely duplicates using SimHash. The duplicate screening is approximate.
- Both models use the same word and two-word TF-IDF features. The pipeline tunes each model on validation macro-F1, saves the winner, then separately scores both models on the frozen test set.
- The pitch targets macro-F1 of at least 0.85 and recall of at least 0.80 for each class. The balanced test estimates performance across the four supported categories. Actual complaint frequencies and cases involving multiple or unsupported products can change results.

The versioned test split uses narratives published in the CFPB's public archive. Raw archives and the training and validation splits stay local. The app examples are fictional. The proposed manual review of 10 test complaints per category is pending.
