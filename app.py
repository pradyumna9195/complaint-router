"""Local ComplaintRouter demo and model evaluation."""
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
EXAMPLES = {
    "Credit card": "A purchase I never made appeared on my card statement. I disputed the charge but it still appears in my balance.",
    "Checking or savings account": "I deposited my paycheck last week, but the bank is still holding the funds and I cannot pay my bills.",
    "Mortgage": "My home loan servicer raised my monthly payment after recalculating the escrow for property taxes.",
    "Debt collection": "A collection agency keeps calling about a balance I do not recognize and has not provided proof that I owe it.",
}


@st.cache_resource
def load_model(filename):
    return joblib.load(ARTIFACTS / filename)


st.set_page_config(page_title="ComplaintRouter")
st.title("ComplaintRouter")
st.write("Suggest a product category for an incoming complaint.")

if not (ARTIFACTS / "selection.json").exists():
    st.error("Train the models first with `python train.py fit`.")
    st.stop()

selection = json.loads((ARTIFACTS / "selection.json").read_text())
winner = selection["selected_model"]
model = load_model(selection["models"][winner]["artifact"])
route, results = st.tabs(["Route a complaint", "Model results"])

with route:
    sample = st.selectbox("Try an example", ["Write your own", *EXAMPLES])
    text = st.text_area("Complaint text", value=EXAMPLES.get(sample, ""), height=160,
                        max_chars=12000, key=f"complaint-{sample}")
    st.caption("Use a fictional or redacted complaint. This prototype covers four product categories.")
    st.caption("English complaints only. The model always chooses one supported category; "
               "it cannot identify unsupported products or resolve complaints involving multiple products. "
               "Human review is required.")
    if st.button("Suggest category", type="primary"):
        if not text.strip():
            st.warning("Enter a complaint first.")
        else:
            prediction = model.predict([text.strip()])[0]
            st.success(f"Suggested category: {prediction}")
            st.caption("Review the suggestion before routing.")

with results:
    st.write(f"Model selected on validation: **{winner}**")
    report_path = ARTIFACTS / "evaluation.json"
    if report_path.exists():
        report = json.loads(report_path.read_text())
        st.caption(f"Held-out set: {report['test_size']} CFPB complaints, balanced across categories.")
        st.dataframe(pd.DataFrame([
            {"Model": name, "Validation macro-F1": item["validation_macro_f1"],
             "Test macro-F1": item["test"]["macro avg"]["f1-score"],
             "Test accuracy": item["test"]["accuracy"]}
            for name, item in report["models"].items()
        ]).round(3), hide_index=True)
        st.write("Test results by category")
        selected = report["models"][winner]
        st.dataframe(pd.DataFrame([
            {"Category": label, "Precision": selected["test"][label]["precision"],
             "Recall": selected["test"][label]["recall"],
             "F1": selected["test"][label]["f1-score"]}
            for label in report["labels"]
        ]).round(3), hide_index=True)
        st.write("Confusion matrix for the selected model")
        st.dataframe(pd.DataFrame(selected["confusion_matrix"],
                                  index=pd.Index(report["labels"], name="Recorded category"),
                                  columns=pd.Index(report["labels"], name="Suggested category")))
    else:
        st.info("The held-out evaluation has yet to be run.")
