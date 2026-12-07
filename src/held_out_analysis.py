"""Summaries calculated from held-out confusion matrices and category totals."""

CATEGORY_RESULTS = "results/attack_category_recall.json"
CATEGORY_FIGURE = "results/figures/attack_category_recall.png"


def error_rates(matrix):
    """Return FPR and FNR, using None when the corresponding class is absent."""
    (tn, fp), (fn, tp) = matrix
    return fp / (fp + tn) if fp + tn else None, fn / (fn + tp) if fn + tp else None


def validate_category_totals(categories, test_scores):
    """Check that the public aggregates reconcile with the recorded attack counts."""
    names = [row["category"] for row in categories]
    if not names or len(set(names)) != len(names) or "Normal" in names:
        raise ValueError("Expected distinct malicious attack categories.")
    for row in categories:
        samples = row["samples"]
        if samples < 1 or row["models"].keys() != test_scores.keys():
            raise ValueError(f"Invalid sample count or model names for {row['category']}.")
        for stats in row["models"].values():
            detected, missed = stats["detected"], stats["missed"]
            if min(detected, missed) < 0 or detected + missed != samples:
                raise ValueError(f"Invalid detection counts for {row['category']}.")
            if stats["recall"] != detected / samples:
                raise ValueError(f"Invalid recall for {row['category']}.")
    for model, result in test_scores.items():
        _, (fn, tp) = result["confusion_matrix"]
        detected = sum(row["models"][model]["detected"] for row in categories)
        missed = sum(row["models"][model]["missed"] for row in categories)
        if (detected, missed) != (tp, fn):
            raise ValueError(f"Category totals for {model} differ from saved test confusion counts.")
