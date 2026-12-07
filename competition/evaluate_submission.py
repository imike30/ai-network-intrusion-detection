"""Validate a CSV submission and score it against the official test labels."""

import argparse
import csv
import json
from pathlib import Path

from src.data_loader import DATA, test_truth
from src.evaluation import evaluate


def read_submission(path):
    predictions = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != ["id", "prediction"]:
            raise ValueError("CSV header must be exactly id,prediction.")
        for line, row in enumerate(reader, start=2):
            if len(row) != 2:
                raise ValueError(f"Line {line} must have exactly two fields.")
            identifier, prediction = row
            if not identifier.isascii() or not identifier.isdecimal() or int(identifier) < 1:
                raise ValueError(f"Line {line} must have a positive integer ID.")
            identifier = int(identifier)
            if identifier in predictions:
                raise ValueError(f"Duplicate identifier {identifier} at line {line}.")
            if prediction not in {"0", "1"}:
                raise ValueError(f"Prediction at line {line} must be 0 or 1.")
            predictions[identifier] = int(prediction)
    return predictions


def aligned_predictions(path, truth):
    """Validate a submission and return its predictions in ground-truth order."""
    if truth.empty or truth["id"].duplicated().any():
        raise ValueError("Ground truth must contain nonempty, unique identifiers.")
    predictions = read_submission(path)
    expected = set(truth["id"])
    missing = expected - predictions.keys()
    unexpected = predictions.keys() - expected
    if missing or unexpected or len(predictions) != len(truth):
        raise ValueError(
            f"Expected {len(truth)} predictions, got {len(predictions)}. "
            f"Missing identifiers ({len(missing)}): {sorted(missing)[:5]}. "
            f"Unexpected identifiers ({len(unexpected)}): {sorted(unexpected)[:5]}."
        )
    return truth["id"].map(predictions)


def score_submission(path, truth):
    return evaluate(truth["label"], aligned_predictions(path, truth))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path)
    parser.add_argument("--data-dir", type=Path, default=DATA)
    args = parser.parse_args()
    try:
        result = score_submission(args.submission, test_truth(args.data_dir))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Error: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
