"""Score a directory of submissions and write the publishable leaderboard."""

import argparse
import csv
from pathlib import Path

from src.data_loader import DATA, ROOT, test_truth
from src.evaluation import METRICS
from src.train_models import MODEL_NAMES

from .evaluate_submission import score_submission
from .generate_predictions import SUBMISSIONS

LEADERBOARD = ROOT / "competition" / "leaderboard.csv"


def write_leaderboard(scores, output=LEADERBOARD):
    ranked = sorted(scores.items(), key=lambda entry: (-entry[1]["f1"], entry[0]))
    with Path(output).open("w", encoding="utf-8", newline="") as stream:
        fields = ["rank", "submission", "model", *METRICS]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for rank, (name, metrics) in enumerate(ranked, start=1):
            writer.writerow({
                "rank": rank, "submission": name, "model": MODEL_NAMES.get(name, name),
                **{metric: metrics[metric] for metric in METRICS},
            })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--submissions-dir", type=Path, default=SUBMISSIONS)
    parser.add_argument("--output", type=Path, default=LEADERBOARD)
    args = parser.parse_args()
    try:
        paths = sorted(args.submissions_dir.glob("*.csv"))
        if not paths or args.output.resolve() in {path.resolve() for path in paths}:
            raise ValueError("Provide submission CSV files and keep the output outside that input set.")
        truth = test_truth(args.data_dir)
        scores = {}
        for path in paths:
            try:
                scores[path.stem] = score_submission(path, truth)
            except (OSError, ValueError, csv.Error) as error:
                raise ValueError(f"{path.name}: {error}") from error
        write_leaderboard(scores, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
