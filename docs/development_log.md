# AI-assisted development log

## Student, ChatGPT, and Codex roles

The student selected Homework 35, obtained and supplied the dataset, shared
the assignment requirements with OpenAI ChatGPT, transferred the resulting
implementation specification to OpenAI Codex, requested independent reviews
of the generated project, and selected the final improvements.

OpenAI ChatGPT helped compare available homework assignments, interpret
Homework 35, select the modeling approaches, and plan the dataset splits and
evaluation methodology. It prepared the original implementation specification
for Codex. After implementation it reviewed the notebooks, documentation,
source code, competition, results, and metric consistency. That review
identified the remaining improvements and informed the follow-up
specification.

OpenAI Codex implemented and verified the module in the workspace. Its work
included dataset inspection, preprocessing, model implementation and
training, notebook creation and execution, competition tooling, debugging
and dependency management, automated testing, documentation, and static
site implementation and verification.

Significant instructions from that prompt included “Inspect the dataset columns
and values before implementing preprocessing,” “Fit all preprocessing steps
only on training data,” and “Do not create fake evaluation outputs.” The
specification also required the two official preprocessed partitions and
selected Logistic Regression and Random Forest as the model families.

Codex used PowerShell, Python, the Python package installer, Jupyter,
scikit-learn, pandas, and Matplotlib. It consulted UNSW Research for the
dataset description and GitHub Docs for the Pages configuration.

## Implementation and verification

1. Codex inspected both CSVs before implementing the feature allowlist. Each
   partition had 45 columns, sequential unique IDs, three categorical feature
   columns, and no empty fields. It retained the observed service token
   `-`. Test label values were checked during inspection and used for
   final scoring. Model fitting and selection used the official training
   partition.
2. The default `python` command resolved to Python 2.7 and the registered
   Python 3.11 executable could not be launched from the sandbox. Codex used
   an ignored workspace-local Python 3.11.9 runtime with the pinned packages
   to execute both notebooks with nbconvert. It reran the improved notebook
   in a clean scratch workspace without the baseline notebook or prior
   results and reproduced the saved metrics.
3. Codex used a second stratified split inside the development training subset
   to satisfy the requirement for tuning while preserving the shared outer
   validation split for comparison. The forest search compared three
   configurations. Both final models were refit on the full official training
   partition before scoring their test submissions.
4. Seven unit tests passed, including synthetic metric examples, malformed
   CSV cases, score alignment and ranking, and checks for training-only
   preprocessing statistics and unseen categories. Codex reran prediction
   generation, single-submission scoring and leaderboard generation from the
   CLI. Both independently generated prediction CSVs and the leaderboard
   matched the notebook outputs byte for byte.
5. Codex built the site from saved metrics and leaderboard data. The builder
   rejects reference leaderboard entries that disagree with the notebook
   metrics. Codex verified the page at 390- and 1,365-pixel widths in Chrome,
   checked local links and displayed metrics, and staged the Pages artifact
   locally. A temporary Git index confirmed that the data, individual
   submissions, and runtime files were excluded.

## Final review and verification

Codex added explanations and pipeline previews to both notebooks. It
executed the two updated preview cells and kept the existing model
execution outputs. It calculated false positive and false negative rates
from the saved confusion matrices and used the saved submissions to calculate
recall by attack category. Both model configurations and the original
experimental outputs were checked against their pre-review hashes.

All 13 unit tests passed, including six new checks for the post-hoc analysis.
An independent ID-based count matched the saved category totals and both
confusion matrices. Codex verified the ignore rules with Git-compatible
file discovery without initializing Git. It checked the local site links,
staged the Pages artifact from aggregate files alone, and verified in Chrome
that both figures loaded and all table columns fit at 390 and 1,365 pixels.

## Lessons and limitations

The detailed specification constrained Codex's choices by fixing the dataset
partitions, model families, leakage exclusions, and scoring rules. An explicit
boundary between fitting, tuning, and test scoring makes it possible to review
which rows influence the estimator. Inspecting the actual CSVs also identified
the UTF-8 byte-order mark and confirmed that `-` is an observed service token.

Modular code let the notebooks reuse pipelines and made the feature allowlist
and fitting boundaries easier to inspect. Successful notebook execution
confirms that the code runs, while leakage checks establish which columns and
training statistics it actually uses. The submission scorer can be tested
separately because it aligns predictions to labels by ID.

The independent ChatGPT review found opportunities to explain the pipelines
in the notebooks and investigate errors that aggregate F1 can hide. The
follow-up derives error rates from saved confusion counts and reconciles the
post-hoc category counts with the original submissions. Comparing the recorded
notebook outputs, saved metrics, leaderboard, and website helps identify
inconsistent AI-generated claims. A reader can rerun those checks and trace
each figure back to the data used to produce it.

The project reports results for a fixed benchmark and seed. Independent
operational traffic and an assessment of analyst workload would be needed to
judge deployment suitability.
