# AI for Networking — Intrusion Detection Module

**AI in Practice · BME MSc 2026 · Homework 35**

Train and compare two supervised classifiers that distinguish normal network
flows (class `0`) from attack flows (class `1`) on UNSW-NB15. The project
includes two notebooks, an ID-based prediction competition, and a static
results website.

## Set up the environment

Use Python 3.11 and run the commands below from the repository root in
PowerShell. The version-pinned dependencies are listed in
[requirements.txt](requirements.txt).

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` in place of
`python` below.

## Get the dataset

Open the source-files download on the [official UNSW-NB15 page](https://research.unsw.edu.au/projects/unsw-nb15-dataset)
and locate the two preprocessed partition CSVs. Place the training file at
`data/UNSW_NB15_training-set.csv` (175,341 rows) and the testing file at
`data/UNSW_NB15_testing-set.csv` (82,332 rows). The loader checks the
preprocessed schema. The four large raw CSVs are unnecessary. Keep the
partition CSVs local and cite UNSW when using the data.

## Run the notebooks

```powershell
python -m notebook
```

In Jupyter, open either notebook and run all cells. Each notebook works
independently. To execute both from the command line and refresh their saved
outputs, run the following command.

```powershell
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=900 notebooks/01_baseline.ipynb notebooks/02_improved.ipynb
```

- [Baseline notebook](notebooks/01_baseline.ipynb) explores the training data,
  fits Logistic Regression, and reports validation metrics and errors.
- [Improved notebook](notebooks/02_improved.ipynb) selects a Random Forest,
  compares both models, and refits and scores both on the official held-out
  test set. It writes the results, reference submissions, and leaderboard.

The shared stratified 80/20 split uses seed 42. A second split inside the
development training subset provides tuning data. The shared outer validation
rows are used for comparison. The pipelines learn preprocessing from fitting
rows and exclude `id`, `attack_cat`, and `label` from the inputs.

## Reproduce the competition

```powershell
python -m competition.generate_predictions
python -m competition.evaluate_submission competition/submissions/random_forest.csv
python -m competition.generate_leaderboard
python -m unittest discover -s tests -v
```

The first command trains the reference models and writes the two files under
`competition/submissions/`. The scorer joins predictions to separately read
test labels by ID. The leaderboard generator ranks every submission in the
folder by F1. See the [competition rules and example](competition/README.md)
for the CSV format, tie-breaking, and local scoring setup.

## Results

| Partition | Model | Accuracy | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|
| Validation | Logistic Regression | 0.9364 | 0.9236 | 0.9883 | 0.9549 |
| Validation | Random Forest | 0.9578 | 0.9576 | 0.9814 | 0.9694 |
| Official test | Logistic Regression | 0.8097 | 0.7536 | 0.9724 | 0.8491 |
| Official test | Random Forest | 0.8684 | 0.8124 | 0.9893 | 0.8922 |

On the official test set, the forest reduced false positives from 14,415 to
10,353 and false negatives from 1,252 to 485. Both models had lower F1 on
the official test set than on development validation. The benchmark dates
to 2015, uses lab-generated traffic, and has public test labels. These
results support a classroom comparison under the official split.
See the [full results](docs/results.md) and [dataset limitations](docs/dataset_pitfalls.md).

## Reproduce the post-hoc analysis

With the official test CSV and existing reference submissions in place, run
the following from the project root.

```powershell
python -m competition.analyze_test_predictions
python website/build.py
```

The analysis matches submissions to official test IDs, checks both test
confusion matrices, and writes [aggregate attack-category counts and recall](results/attack_category_recall.json)
and a [comparison chart](results/figures/attack_category_recall.png).
`attack_cat` is read only at evaluation time. The site build calculates
false positive and false negative rates from the saved test confusion
matrices. These commands reuse existing predictions and metrics.

## View the website

Open [website/index.html](website/index.html) in a browser. After refreshing
the post-hoc analysis or leaderboard, rebuild the page and results notes.

```powershell
python website/build.py
```

The site build uses only Python's standard library and the saved experiment
outputs. **Deploy project website** stages the generated page, stylesheet,
test confusion matrices, category chart and aggregates, and leaderboard.
The workflow links notebooks and documentation to the same commit in the
public repository. The build needs neither the dataset nor individual
submissions.

## Project layout and notes

| Path | Contents |
|---|---|
| `data/` | Local dataset placement |
| `src/` | Data loading, pipeline construction, model fitting, and metrics |
| `notebooks/` | Two executable notebooks with recorded outputs |
| `competition/` | Prediction, scoring, and leaderboard commands |
| `results/` | Machine-readable metrics and figures |
| `website/` | Static page, styling, and build script |
| `tests/` | Metric, preprocessing, and competition checks |
| `docs/` | [Theory](docs/theory.md), [pitfalls](docs/dataset_pitfalls.md), [results](docs/results.md), and [development log](docs/development_log.md) |

The student selected the assignment, supplied the dataset, transferred the
ChatGPT-generated specification to Codex, requested independent reviews, and
selected the final improvements. OpenAI ChatGPT helped interpret and plan the
assignment and reviewed the implementation and results. OpenAI Codex
implemented and verified the project in the workspace.
[AI-assisted development log](docs/development_log.md)

The [MIT license](LICENSE) covers this project's code and documentation.
UNSW-NB15 is distributed separately under the original provider's terms.
[UNSW-NB15 dataset and references](https://research.unsw.edu.au/projects/unsw-nb15-dataset)
