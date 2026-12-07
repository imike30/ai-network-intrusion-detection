# UNSW-NB15 mini-competition

Predict whether each official test record is normal traffic (`0`) or attack
traffic (`1`). The reference entries are Logistic Regression and Random Forest.
See the [generated leaderboard](leaderboard.csv).

Use the provided development split for experiments and train using rows from the
official training CSV only. The official test CSV has 82,332 rows. Use its
`id` field as the submission key and keep it out of the model features. Generate
predictions using the 42 feature fields. The test label and attack category are
reserved for evaluation and must stay out of modeling and submission files.

The CSV must have exactly the following header and one prediction per test ID.
Rows may be in any order. The [example CSV](example_submission.csv) shows
the first three rows of a submission predicting normal for every flow.
It illustrates the file format. The scorer expects all 82,332 rows.

```csv
id,prediction
1,0
2,0
3,0
```

From the project root, after following the [setup instructions](../README.md),
use these commands with the project environment active.

```powershell
python -m competition.generate_predictions
python -m competition.evaluate_submission competition/submissions/random_forest.csv
python -m competition.generate_leaderboard
```

For another model, use `src.data_loader.training_data` to obtain allowed training
rows, `model_inputs` to select the feature columns, and `test_inputs` to obtain
test IDs and features. Save your CSV as
`competition/submissions/your_model.csv`. The leaderboard generator scores every
CSV in that folder. Organizers can pass `--submissions-dir` to score a different
folder and `--output` to keep a separate leaderboard. The generated
`random_forest.csv` is a complete, valid example produced by a fitted model.

The scorer checks the header, number of rows, field count, binary prediction
values, duplicate IDs, missing IDs, and unexpected IDs. It matches by ID and
reports accuracy, precision, recall and F1 with attack as the positive class.
Rankings use descending full-precision F1, followed by lexicographic submission
filename stem for exact ties.

This is a reproducible educational competition. The original UNSW-NB15 test data
and labels are public, so the results depend on participants respecting the
training boundary. Local scoring reads only `id` and `label` from the official
test CSV in `data/`. Grading labels and individual submissions stay out of the
public repository. The publishable leaderboard contains aggregate scores.
