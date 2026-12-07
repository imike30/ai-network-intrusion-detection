"""Report aggregate attack-category recall from existing official test submissions."""

import argparse
import csv
import json
from pathlib import Path

from src.data_loader import DATA, ROOT, TEST, binary_labels, read_partition
from src.evaluation import evaluate
from src.held_out_analysis import CATEGORY_FIGURE, CATEGORY_RESULTS, validate_category_totals
from src.train_models import MODEL_NAMES

from .evaluate_submission import aligned_predictions
from .generate_predictions import SUBMISSIONS


def category_recall(truth, submissions, test_scores):
    labels = binary_labels(truth)
    attacks = truth.loc[labels.eq(1), "attack_cat"].str.strip()
    if attacks.isna().any() or attacks.isin(["", "Normal"]).any():
        raise ValueError("Every positive test record must have a malicious attack category.")

    counts = attacks.value_counts()
    categories = {
        category: {"category": category, "samples": int(samples), "models": {}}
        for category, samples in sorted(counts.items(), key=lambda entry: (-entry[1], entry[0]))
    }
    for model, path in submissions.items():
        predictions = aligned_predictions(path, truth)
        if evaluate(labels, predictions)["confusion_matrix"] != test_scores[model]["confusion_matrix"]:
            raise ValueError(f"Predictions for {model} differ from the saved test confusion matrix.")
        detected = predictions.loc[attacks.index].groupby(attacks).sum()
        for category, row in categories.items():
            hits = int(detected[category])
            row["models"][model] = {
                "detected": hits,
                "missed": row["samples"] - hits,
                "recall": hits / row["samples"],
            }
    rows = list(categories.values())
    validate_category_totals(rows, test_scores)
    return rows


def plot_category_recall(categories, output):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    positions = range(len(categories))
    for (model, label), offset, color in zip(MODEL_NAMES.items(), [-0.18, 0.18], ["#507a9e", "#147d73"]):
        ax.barh(
            [position + offset for position in positions],
            [row["models"][model]["recall"] for row in categories],
            height=0.32, color=color, label=label,
        )
    ax.set_yticks(positions, [f"{row['category']} ({row['samples']:,})" for row in categories])
    ax.invert_yaxis()
    ax.set(xlim=(0, 1), xlabel="Attack recall", title="Recall by attack category on the official test set")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.06), ncols=2, frameon=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--submissions-dir", type=Path, default=SUBMISSIONS)
    args = parser.parse_args()
    try:
        metrics = json.loads((ROOT / "results/metrics.json").read_text(encoding="utf-8"))
        truth = read_partition(TEST, ("id", "label", "attack_cat"), args.data_dir)
        submissions = {name: args.submissions_dir / f"{name}.csv" for name in MODEL_NAMES}
        rows = category_recall(truth, submissions, metrics["test"])
        plot_category_recall(rows, ROOT / CATEGORY_FIGURE)
        (ROOT / CATEGORY_RESULTS).write_text(
            json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Error: {error}\n")
    print(f"Wrote {CATEGORY_RESULTS} and {CATEGORY_FIGURE} from saved predictions.")


if __name__ == "__main__":
    main()
