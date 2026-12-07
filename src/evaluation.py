"""Binary metrics and figures with a fixed Normal, Attack class order."""

from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

METRICS = ("accuracy", "precision", "recall", "f1")


def evaluate(truth, predictions):
    precision, recall, f1, _ = precision_recall_fscore_support(
        truth, predictions, average="binary", pos_label=1, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(truth, predictions)),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "confusion_matrix": confusion_matrix(truth, predictions, labels=[0, 1]).tolist(),
    }


def plot_confusion(ax, result, title):
    from sklearn.metrics import ConfusionMatrixDisplay
    import numpy as np

    display = ConfusionMatrixDisplay(
        np.array(result["confusion_matrix"]), display_labels=["Normal", "Attack"]
    )
    display.plot(ax=ax, cmap="Blues", colorbar=False, values_format="d")
    ax.set_title(title)
