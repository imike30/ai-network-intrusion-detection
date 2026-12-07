"""Build the static site and results notes from the saved experiment outputs."""

import argparse
import csv
import json
import shutil
import sys
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.held_out_analysis import CATEGORY_FIGURE, CATEGORY_RESULTS, error_rates, validate_category_totals

SITE = ROOT / "website"
NAMES = {"logistic_regression": "Logistic Regression", "random_forest": "Random Forest"}
METRICS = {"accuracy": "Accuracy", "precision": "Precision", "recall": "Recall", "f1": "F1"}


def render_table(headers, rows, row_header=0):
    heading = "".join(f'<th scope="col">{escape(title)}</th>' for title in headers)
    body = []
    for row in rows:
        cells = [
            f'<th scope="row">{escape(value)}</th>' if index == row_header else f"<td>{escape(value)}</td>"
            for index, value in enumerate(row)
        ]
        body.append(f"<tr>{''.join(cells)}</tr>")
    return f"<thead><tr>{heading}</tr></thead>\n<tbody>{''.join(body)}</tbody>"


def html_table(scores, ranked=False):
    headers = ["Model", *METRICS.values()]
    rows = [[score["model"], *(f"{float(score[key]):.4f}" for key in METRICS)] for score in scores]
    if ranked:
        return render_table(["Rank", *headers], [[score["rank"], *row] for score, row in zip(scores, rows)], 1)
    return render_table(headers, rows)


def comparison(scores, partition):
    winner = max(scores, key=lambda name: scores[name]["f1"])
    difference = abs(scores["random_forest"]["f1"] - scores["logistic_regression"]["f1"])
    if difference == 0:
        return f"The models tied on {partition} F1."
    return f"{NAMES[winner]} led {partition} F1 by {difference * 100:.2f} percentage points."


def error_summary(scores):
    lines = []
    for name, result in scores.items():
        (_, fp), (fn, _) = result["confusion_matrix"]
        lines.append(f"{NAMES[name]} produced {fp:,} false positives and {fn:,} false negatives.")
    return " ".join(lines)


def error_rate_rows(scores):
    return [
        [model_name, *(f"{rate:.2%}" if rate is not None else "N/A"
                       for rate in error_rates(scores[name]["confusion_matrix"]))]
        for name, model_name in NAMES.items()
    ]


def error_rate_summary(scores):
    fpr, fnr = error_rates(scores["random_forest"]["confusion_matrix"])
    return (
        f"Random Forest detected about {1 - fnr:.0%} of attacks and flagged about {fpr:.0%} of normal "
        "flows as attacks. That false positive rate could overload analysts in a real network. "
        "Precision depends partly on attack prevalence. Operational networks may have far fewer "
        "attacks proportionally than UNSW-NB15, so even the same error rates can yield many more "
        "false alerts per true alert. These benchmark results support model comparison. Production "
        "readiness requires evidence from operational traffic and an assessment of alert workload."
    )


def category_table_rows(categories):
    return [
        [row["category"], f"{row['samples']:,}", *(f"{row['models'][name]['recall']:.2%}" for name in NAMES)]
        for row in categories
    ]


def category_summary(categories):
    low_points = []
    high_points = []
    for name, model_name in NAMES.items():
        recalls = [row["models"][name]["recall"] for row in categories]
        lowest = ", ".join(row["category"] for row, recall in zip(categories, recalls) if recall == min(recalls))
        highest = ", ".join(row["category"] for row, recall in zip(categories, recalls) if recall == max(recalls))
        low_points.append(f"{lowest} for {model_name} ({min(recalls):.2%})")
        high_points.append(f"{highest} for {model_name} ({max(recalls):.2%})")

    changes = [
        row["models"]["random_forest"]["recall"] - row["models"]["logistic_regression"]["recall"]
        for row in categories
    ]
    improved = sum(change > 0 for change in changes)
    reduced = [
        f"{row['category']} ({-change * 100:.2f} percentage points lower)"
        for row, change in zip(categories, changes) if change < 0
    ]
    comparison = f"Random Forest improved recall in {improved} of {len(categories)} categories."
    if reduced:
        comparison += " Its recall fell for " + ", ".join(reduced) + "."
    rare = min(categories, key=lambda row: row["samples"])
    return (
        "Highest recall was recorded on " + " and ".join(high_points) + ". "
        "The lowest recall was on " + " and ".join(low_points) + ". " + comparison +
        f" Aggregate F1 can hide weaker detection on individual categories. For {rare['category']},"
        f" one prediction changes recall by {100 / rare['samples']:.2f} percentage points because"
        f" the test set has only {rare['samples']:,} examples."
    )


def markdown_results(metrics, categories):
    rows = metrics["rows"]
    forest = metrics["forest_parameters"]
    lines = [
        "# Experimental results",
        "",
        f"The official training file contains {rows['training']:,} flows. The shared outer "
        f"validation subset contains {rows['validation']:,} flows. The official held-out test "
        f"file contains {rows['test']:,} flows. All reported precision, recall and F1 scores "
        "treat attack as the positive class.",
        "",
        "## Model selection",
        "",
        "The training subset was split again for tuning. The three 60-tree candidates achieved "
        "the following attack-class F1 scores on that inner tuning subset.",
        "",
        "| Maximum depth | Minimum leaf size | Class weight | Tuning F1 |",
        "|---:|---:|---|---:|",
    ]
    for trial in metrics["forest_trials"]:
        params = trial["parameters"]
        lines.append(
            f"| {params['max_depth']} | {params['min_samples_leaf']} | "
            f"{params['class_weight'] or 'None'} | {trial['metrics']['f1']:.4f} |"
        )
    lines += [
        "",
        f"The selected forest used {forest['n_estimators']} trees, depth {forest['max_depth']}, "
        f"minimum leaf size {forest['min_samples_leaf']}, and "
        f"class weight `{forest['class_weight']}`.",
    ]
    for key, title in [("validation", "Shared outer validation"), ("test", "Official held-out test")]:
        scores = metrics[key]
        lines += [
            "", f"## {title}", "",
            "| Model | Accuracy | Precision | Recall | F1 |",
            "|---|---:|---:|---:|---:|",
        ]
        for name, model_name in NAMES.items():
            values = " | ".join(f"{scores[name][metric]:.4f}" for metric in METRICS)
            lines.append(f"| {model_name} | {values} |")
        lines.extend(["", comparison(scores, key), error_summary(scores)])
    lines += [
        "",
        "Each model's test F1 was lower than its validation F1. The test partition has a "
        "different class balance, and the score change alone cannot identify its causes. "
        "The Random Forest reduced both kinds of errors on the official test set, "
        "while its validation recall was lower than the baseline's.",
        "",
        "![Official test confusion matrices](../results/figures/test_confusion.png)",
        "",
        "### False positive and false negative rates",
        "",
        "False positive rate is the fraction of normal flows flagged as attacks (FP / (FP + TN)). "
        "False negative rate is the fraction of attack flows missed (FN / (FN + TP)). "
        "Both rates are calculated from the saved test confusion matrices.",
        "",
        "| Model | False positive rate | False negative rate |",
        "|---|---:|---:|",
        *("| " + " | ".join(row) + " |" for row in error_rate_rows(metrics["test"])),
        "",
        error_rate_summary(metrics["test"]),
        "",
        "### Recall by attack category",
        "",
        "This post-hoc evaluation joins saved predictions to the official test records by ID. "
        "For each category, recall is the number of detected attacks divided by the number of "
        "test attacks in that category. The category labels are used only for evaluation.",
        "",
        "| Attack category | Test samples | Logistic Regression recall | Random Forest recall |",
        "|---|---:|---:|---:|",
        *("| " + " | ".join(row) + " |" for row in category_table_rows(categories)),
        "",
        f"![Grouped horizontal bar chart of recall by attack category](../{CATEGORY_FIGURE})",
        "",
        category_summary(categories),
        "",
        f"The [aggregate category data](../{CATEGORY_RESULTS}) includes detected and missed counts. "
        "To reproduce the analysis using the official test CSV and the original submissions, run "
        "`python -m competition.analyze_test_predictions` from the repository root, followed by "
        "`python website/build.py`.",
        "",
        "See the [saved metrics](../results/metrics.json) for full precision and the "
        "[leaderboard CSV](../competition/leaderboard.csv) for the ranked submissions.",
        "",
    ]
    return "\n".join(lines)


def build(output, repo_url, repo_ref, deployed=False):
    metrics = json.loads((ROOT / "results/metrics.json").read_text(encoding="utf-8"))
    categories = json.loads((ROOT / CATEGORY_RESULTS).read_text(encoding="utf-8"))
    validate_category_totals(categories, metrics["test"])
    with (ROOT / "competition/leaderboard.csv").open(newline="", encoding="utf-8") as file:
        leaderboard = list(csv.DictReader(file))
    for name, scores in metrics["test"].items():
        reference = next((entry for entry in leaderboard if entry["submission"] == name), None)
        if reference is None or any(float(reference[key]) != scores[key] for key in METRICS):
            raise ValueError(f"Leaderboard scores for {name} differ from saved test metrics.")
    rows = metrics["rows"]
    validation = [{"model": NAMES[name], **scores} for name, scores in metrics["validation"].items()]
    hero = "".join(
        f"<div><dt>{escape(NAMES[name])}</dt><dd>{scores['f1']:.4f}</dd></div>"
        for name, scores in sorted(metrics["test"].items(), key=lambda entry: -entry[1]["f1"])
    )
    errors = error_summary(metrics["test"])
    prefix = "" if deployed else "../"
    resources = f"{repo_url.rstrip('/')}/blob/{repo_ref}/" if deployed else prefix
    template = Template((SITE / "index.template.html").read_text(encoding="utf-8"))
    html = template.substitute(
        prefix=prefix, resources=escape(resources), hero_scores=f"<dl>{hero}</dl>",
        test_rows=f"{rows['test']:,}", training_rows=f"{rows['training']:,}",
        validation_rows=f"{rows['validation']:,}",
        comparison=escape(comparison(metrics["validation"], "validation") + " "
                          + comparison(metrics["test"], "official test")),
        validation_table=html_table(validation), leaderboard_table=html_table(leaderboard, ranked=True),
        matrix_alt=escape("Two confusion matrices, one per classifier. " + errors),
        test_errors=escape(errors),
        error_rate_table=render_table(
            ["Model", "False positive rate", "False negative rate"], error_rate_rows(metrics["test"])
        ),
        error_rate_summary=escape(error_rate_summary(metrics["test"])),
        category_table=render_table(
            ["Attack category", "Test samples", "Logistic Regression", "Random Forest"],
            category_table_rows(categories),
        ),
        category_summary=escape(category_summary(categories)),
        category_figure=prefix + CATEGORY_FIGURE,
        category_results=prefix + CATEGORY_RESULTS,
        repository_url=escape(repo_url or f"{prefix}README.md"),
        repository_label="Public GitHub repository and setup" if repo_url else "Project README and setup",
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(html, encoding="utf-8", newline="\n")
    if deployed:
        for relative in (
            "competition/leaderboard.csv", "results/figures/test_confusion.png", CATEGORY_FIGURE, CATEGORY_RESULTS
        ):
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        shutil.copyfile(SITE / "style.css", output / "style.css")
    else:
        (ROOT / "docs/results.md").write_text(markdown_results(metrics, categories), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages-dir", type=Path, help="Stage a standalone GitHub Pages artifact.")
    parser.add_argument("--repo-url", help="Public repository URL to link from the site.")
    parser.add_argument("--repo-ref", default="main", help="Commit or branch for GitHub file links.")
    args = parser.parse_args()
    if args.pages_dir and not args.repo_url:
        parser.error("--pages-dir requires --repo-url for the published notebook and documentation links.")
    build(args.pages_dir or SITE, args.repo_url, args.repo_ref, deployed=args.pages_dir is not None)


if __name__ == "__main__":
    main()
