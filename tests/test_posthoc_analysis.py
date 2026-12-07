import tempfile
import unittest
from pathlib import Path

import pandas as pd

from competition.analyze_test_predictions import category_recall
from src.held_out_analysis import error_rates, validate_category_totals


class TestErrorRates(unittest.TestCase):
    def test_denominators_follow_true_classes(self):
        self.assertEqual(error_rates([[6, 2], [1, 4]]), (0.25, 0.2))

    def test_missing_class_has_undefined_rate(self):
        self.assertEqual(error_rates([[0, 0], [1, 4]]), (None, 0.2))
        self.assertEqual(error_rates([[6, 2], [0, 0]]), (0.25, None))


class TestCategoryRecall(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "model.csv"
        path.write_text("id,prediction\n4,0\n1,1\n3,1\n2,1\n", encoding="utf-8")
        self.submissions = {"model": path}
        self.truth = pd.DataFrame(
            {"id": [3, 1, 4, 2], "label": [1, 0, 1, 1],
             "attack_cat": ["Analysis", "Normal", "Analysis", "Generic"]}
        )
        self.scores = {"model": {"confusion_matrix": [[0, 1], [1, 2]]}}

    def test_joins_shuffled_ids_and_excludes_normal_traffic(self):
        rows = category_recall(self.truth, self.submissions, self.scores)
        self.assertEqual(rows, [
            {"category": "Analysis", "samples": 2, "models": {
                "model": {"detected": 1, "missed": 1, "recall": 0.5}
            }},
            {"category": "Generic", "samples": 1, "models": {
                "model": {"detected": 1, "missed": 0, "recall": 1.0}
            }},
        ])

    def test_rejects_submission_with_different_confusion_counts(self):
        self.scores["model"]["confusion_matrix"] = [[1, 0], [1, 2]]
        with self.assertRaisesRegex(ValueError, "saved test confusion matrix"):
            category_recall(self.truth, self.submissions, self.scores)

    def test_rejects_incomplete_aggregate(self):
        rows = category_recall(self.truth, self.submissions, self.scores)
        with self.assertRaisesRegex(ValueError, "differ from saved test confusion counts"):
            validate_category_totals(rows[:1], self.scores)

    def test_rejects_wrong_category_recall(self):
        rows = category_recall(self.truth, self.submissions, self.scores)
        rows[0]["models"]["model"]["recall"] = 0.75
        with self.assertRaisesRegex(ValueError, "Invalid recall"):
            validate_category_totals(rows, self.scores)
