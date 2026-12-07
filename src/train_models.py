"""Fit the two classifiers and select the forest on development data."""

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .data_loader import SEED, binary_labels, model_inputs
from .evaluation import evaluate
from .preprocessing import make_preprocessor

BASELINE = "Logistic Regression"
FOREST = "Random Forest"
MODEL_NAMES = {"logistic_regression": BASELINE, "random_forest": FOREST}
FOREST_CANDIDATES = (
    {"max_depth": 14, "min_samples_leaf": 5, "class_weight": None},
    {"max_depth": 22, "min_samples_leaf": 2, "class_weight": None},
    {"max_depth": 22, "min_samples_leaf": 2, "class_weight": "balanced"},
)


def baseline_model():
    return Pipeline([
        ("preprocess", make_preprocessor(scale_numeric=True)),
        ("classifier", LogisticRegression(max_iter=1500, random_state=SEED)),
    ])


def forest_model(parameters):
    return Pipeline([
        ("preprocess", make_preprocessor(scale_numeric=False)),
        ("classifier", RandomForestClassifier(
            n_estimators=60, n_jobs=4, random_state=SEED, **parameters
        )),
    ])


def fit_baseline(split):
    x_train, x_validation, y_train, y_validation = split
    model = baseline_model().fit(x_train, y_train)
    return evaluate(y_validation, model.predict(x_validation))


def select_forest(split):
    x_train, x_validation, y_train, y_validation = split
    x_inner, x_tune, y_inner, y_tune = train_test_split(
        x_train, y_train, test_size=0.2, stratify=y_train, random_state=SEED
    )
    trials = []
    for parameters in FOREST_CANDIDATES:
        model = forest_model(parameters).fit(x_inner, y_inner)
        result = evaluate(y_tune, model.predict(x_tune))
        trials.append({"parameters": parameters, "metrics": result})
    best = max(trials, key=lambda trial: trial["metrics"]["f1"])
    model = forest_model(best["parameters"]).fit(x_train, y_train)
    validation = evaluate(y_validation, model.predict(x_validation))
    return best["parameters"], trials, validation, model


def fit_final_models(frame, forest_parameters):
    features, labels = model_inputs(frame), binary_labels(frame)
    return {
        "logistic_regression": baseline_model().fit(features, labels),
        "random_forest": forest_model(forest_parameters).fit(features, labels),
    }
