# Experimental results

The official training file contains 175,341 flows. The shared outer validation subset contains 35,069 flows. The official held-out test file contains 82,332 flows. All reported precision, recall and F1 scores treat attack as the positive class.

## Model selection

The training subset was split again for tuning. The three 60-tree candidates achieved the following attack-class F1 scores on that inner tuning subset.

| Maximum depth | Minimum leaf size | Class weight | Tuning F1 |
|---:|---:|---|---:|
| 14 | 5 | None | 0.9615 |
| 22 | 2 | None | 0.9683 |
| 22 | 2 | balanced | 0.9651 |

The selected forest used 60 trees, depth 22, minimum leaf size 2, and class weight `None`.

## Shared outer validation

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.9364 | 0.9236 | 0.9883 | 0.9549 |
| Random Forest | 0.9578 | 0.9576 | 0.9814 | 0.9694 |

Random Forest led validation F1 by 1.45 percentage points.
Logistic Regression produced 1,950 false positives and 280 false negatives. Random Forest produced 1,038 false positives and 443 false negatives.

## Official held-out test

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.8097 | 0.7536 | 0.9724 | 0.8491 |
| Random Forest | 0.8684 | 0.8124 | 0.9893 | 0.8922 |

Random Forest led test F1 by 4.31 percentage points.
Logistic Regression produced 14,415 false positives and 1,252 false negatives. Random Forest produced 10,353 false positives and 485 false negatives.

Each model's test F1 was lower than its validation F1. The test partition has a different class balance, and the score change alone cannot identify its causes. The Random Forest reduced both kinds of errors on the official test set, while its validation recall was lower than the baseline's.

![Official test confusion matrices](../results/figures/test_confusion.png)

### False positive and false negative rates

False positive rate is the fraction of normal flows flagged as attacks (FP / (FP + TN)). False negative rate is the fraction of attack flows missed (FN / (FN + TP)). Both rates are calculated from the saved test confusion matrices.

| Model | False positive rate | False negative rate |
|---|---:|---:|
| Logistic Regression | 38.96% | 2.76% |
| Random Forest | 27.98% | 1.07% |

Random Forest detected about 99% of attacks and flagged about 28% of normal flows as attacks. That false positive rate could overload analysts in a real network. Precision depends partly on attack prevalence. Operational networks may have far fewer attacks proportionally than UNSW-NB15, so even the same error rates can yield many more false alerts per true alert. These benchmark results support model comparison. Production readiness requires evidence from operational traffic and an assessment of alert workload.

### Recall by attack category

This post-hoc evaluation joins saved predictions to the official test records by ID. For each category, recall is the number of detected attacks divided by the number of test attacks in that category. The category labels are used only for evaluation.

| Attack category | Test samples | Logistic Regression recall | Random Forest recall |
|---|---:|---:|---:|
| Generic | 18,871 | 99.91% | 100.00% |
| Exploits | 11,132 | 94.11% | 99.76% |
| Fuzzers | 6,062 | 93.39% | 92.51% |
| DoS | 4,089 | 97.70% | 99.98% |
| Reconnaissance | 3,496 | 99.63% | 100.00% |
| Analysis | 677 | 91.43% | 100.00% |
| Backdoor | 583 | 98.80% | 100.00% |
| Shellcode | 378 | 98.68% | 99.21% |
| Worms | 44 | 97.73% | 100.00% |

![Grouped horizontal bar chart of recall by attack category](../results/figures/attack_category_recall.png)

Highest recall was recorded on Generic for Logistic Regression (99.91%) and Generic, Reconnaissance, Analysis, Backdoor, Worms for Random Forest (100.00%). The lowest recall was on Analysis for Logistic Regression (91.43%) and Fuzzers for Random Forest (92.51%). Random Forest improved recall in 8 of 9 categories. Its recall fell for Fuzzers (0.87 percentage points lower). Aggregate F1 can hide weaker detection on individual categories. For Worms, one prediction changes recall by 2.27 percentage points because the test set has only 44 examples.

The [aggregate category data](../results/attack_category_recall.json) includes detected and missed counts. To reproduce the analysis using the official test CSV and the original submissions, run `python -m competition.analyze_test_predictions` from the repository root, followed by `python website/build.py`.

See the [saved metrics](../results/metrics.json) for full precision and the [leaderboard CSV](../competition/leaderboard.csv) for the ranked submissions.
