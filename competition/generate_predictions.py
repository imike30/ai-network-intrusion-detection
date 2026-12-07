"""Train the reference models and write test predictions without reading test labels."""

import argparse
from pathlib import Path

import pandas as pd

from src.data_loader import DATA, ROOT, development_split, test_inputs, training_data
from src.train_models import fit_final_models, select_forest

SUBMISSIONS = ROOT / "competition" / "submissions"


def write_predictions(models, output_dir=SUBMISSIONS, data_dir=DATA):
    identifiers, features = test_inputs(data_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, model in models.items():
        path = output_dir / f"{name}.csv"
        pd.DataFrame({"id": identifiers, "prediction": model.predict(features)}).to_csv(
            path, index=False
        )
        paths[name] = path
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--output-dir", type=Path, default=SUBMISSIONS)
    args = parser.parse_args()
    try:
        frame = training_data(args.data_dir)
        parameters, _, _, _ = select_forest(development_split(frame))
        paths = write_predictions(fit_final_models(frame, parameters), args.output_dir, args.data_dir)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    for path in paths.values():
        print(path)


if __name__ == "__main__":
    main()
