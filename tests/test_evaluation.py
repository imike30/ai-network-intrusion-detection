import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from competition.evaluate_submission import score_submission
from competition.generate_leaderboard import write_leaderboard
from src.data_loader import CATEGORICAL, FEATURES, NUMERIC, model_inputs, training_data
from src.evaluation import evaluate
from src.preprocessing import make_preprocessor


class MetricsTests(unittest.TestCase):
    def test_attack_is_positive(self):
        result = evaluate([0, 0, 1, 1, 1], [0, 1, 1, 0, 1])
        self.assertEqual(result["confusion_matrix"], [[1, 1], [1, 2]])
        self.assertAlmostEqual(result["accuracy"], 0.6)
        for key in ("precision", "recall", "f1"):
            self.assertAlmostEqual(result[key], 2 / 3)

    def test_no_positive_predictions(self):
        result = evaluate([0, 1], [0, 0])
        self.assertEqual([result[key] for key in ("precision", "recall", "f1")], [0, 0, 0])


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "submission.csv"
        self.truth = pd.DataFrame({"id": [1, 2, 3], "label": [0, 1, 0]})

    def score(self, content):
        self.path.write_text(content, encoding="utf-8")
        return score_submission(self.path, self.truth)

    def test_aligns_rows_by_id(self):
        self.assertEqual(self.score("id,prediction\n3,0\n1,0\n2,1\n")["f1"], 1)

    def test_rejects_malformed_submissions(self):
        cases = {
            "header": "number,label\n",
            "exactly two": "id,prediction\n1,0,1\n",
            "must be 0 or 1": "id,prediction\n1,2\n",
            "positive integer ID": "id,prediction\n1.0,0\n",
            "Duplicate identifier": "id,prediction\n1,0\n1,1\n",
            "Expected 3 predictions, got 1": "id,prediction\n1,0\n",
            "Missing identifiers": "id,prediction\n1,0\n2,0\n4,0\n",
            "Unexpected identifiers": "id,prediction\n1,0\n2,0\n3,0\n4,0\n",
        }
        for message, content in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.score(content)

    def test_leaderboard_ranks_f1_then_filename(self):
        scores = {
            "zeta": evaluate([0, 1], [0, 1]),
            "alpha": evaluate([0, 1], [0, 0]),
            "beta": evaluate([0, 1], [0, 1]),
        }
        write_leaderboard(scores, self.path)
        with self.path.open(encoding="utf-8", newline="") as stream:
            self.assertEqual(
                [row["submission"] for row in csv.DictReader(stream)], ["beta", "zeta", "alpha"]
            )

    def test_missing_dataset_is_actionable(self):
        with self.assertRaisesRegex(FileNotFoundError, "official preprocessed CSV"):
            training_data(self.path.parent)


class PreprocessingTests(unittest.TestCase):
    def test_training_statistics_and_unknown_categories(self):
        frame = pd.DataFrame({name: [1, 3, 999] for name in NUMERIC}, dtype=float)
        frame.loc[2, NUMERIC[0]] = np.nan
        for name in CATEGORICAL:
            frame[name] = ["known", "known", "unseen"]
        frame["id"] = [1, 2, 3]
        frame["attack_cat"] = ["Normal", "Normal", "Attack"]
        frame["label"] = [0, 0, 1]
        inputs = model_inputs(frame)
        self.assertEqual(tuple(inputs.columns), FEATURES)
        preprocessor = make_preprocessor(scale_numeric=True).fit(inputs.iloc[:2])
        self.assertEqual(preprocessor.named_transformers_["numeric"]["impute"].statistics_[0], 2)
        self.assertEqual(preprocessor.named_transformers_["numeric"]["scale"].mean_[0], 2)
        self.assertNotIn("proto_unseen", preprocessor.get_feature_names_out())
        transformed = preprocessor.transform(inputs.iloc[[2]])
        self.assertEqual(transformed[0, 0], 0)
        self.assertEqual(transformed[0, len(NUMERIC)], 0)
