"""Exercise actual Streamlit interactions using the saved models; never fit models."""
import json
import unittest
from unittest.mock import patch

import pandas as pd
from sklearn.pipeline import Pipeline
from streamlit.testing.v1 import AppTest

from prepare import PRODUCTS, ROOT


class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def test_all_four_examples(self):
        self.assertEqual(set(self.app.selectbox[0].options), {"Write your own", *PRODUCTS})
        for category in PRODUCTS:
            with self.subTest(category=category):
                self.app.selectbox[0].select(category).run()
                self.assertTrue(self.app.text_area[0].value.strip())
                self.app.button[0].click().run()
                self.assertFalse(self.app.exception)
                self.assertEqual(self.app.success[0].value, f"Suggested category: {category}")

    def test_custom_input_clearing_and_whitespace(self):
        self.app.text_area[0].input("My mortgage servicer increased my escrow payment for my home loan.").run()
        self.app.button[0].click().run()
        self.assertEqual(self.app.success[0].value, "Suggested category: Mortgage")
        for empty in ("", " \t\n "):
            self.app.text_area[0].input(empty).run()
            self.assertFalse(self.app.success, "Clearing input must remove the previous prediction")
            with patch.object(Pipeline, "predict", side_effect=AssertionError("Empty input was predicted")):
                self.app.button[0].click().run()
            self.assertFalse(self.app.exception)
            self.assertFalse(self.app.success)
            self.assertEqual(self.app.warning[0].value, "Enter a complaint first.")

    def test_metrics_matrix_and_validation_selection(self):
        report = json.loads((ROOT / "artifacts/evaluation.json").read_text())
        selection = json.loads((ROOT / "artifacts/selection.json").read_text())
        winner = max(selection["models"], key=lambda m: selection["models"][m]["validation_macro_f1"])
        self.assertEqual(selection["selected_model"], winner)
        self.assertEqual(report["selected_model"], winner)
        self.assertEqual(report["labels"], list(PRODUCTS))
        displayed = self.app.dataframe[0].value.set_index("Model")
        for name, item in report["models"].items():
            self.assertEqual(displayed.loc[name, "Validation macro-F1"], round(item["validation_macro_f1"], 3))
            self.assertEqual(displayed.loc[name, "Test macro-F1"], round(item["test"]["macro avg"]["f1-score"], 3))
            self.assertEqual(displayed.loc[name, "Test accuracy"], round(item["test"]["accuracy"], 3))
        expected = pd.DataFrame(report["models"][winner]["confusion_matrix"],
                                index=pd.Index(PRODUCTS, name="Recorded category"),
                                columns=pd.Index(PRODUCTS, name="Suggested category"))
        pd.testing.assert_frame_equal(self.app.dataframe[2].value, expected)
        self.assertTrue(any("Human review is required" in caption.value for caption in self.app.caption))


if __name__ == "__main__":
    unittest.main()
