# Flow-based network intrusion detection

## What a network intrusion detection system does

A network intrusion detection system (NIDS) monitors network activity for signs
of attacks or policy violations. It raises alerts that an analyst or another
system can investigate. A signature-based detector looks for known patterns. A
learned detector uses examples to estimate whether new observations resemble
traffic labeled as malicious. In either case, alerts have value only if the
necessary observations are available and the investigation workload is manageable.

Packet inspection analyzes individual packets and can use their payloads when
available. Flow-based inspection summarizes related traffic as a record. A
flow is often keyed by protocol, source and destination IP addresses, and
source and destination ports. Flow records can describe duration, packet and
byte counts in each direction, and timing between packets. The definitions and
timeouts depend on the collector. Flow summaries are compact and can be useful
when payloads are encrypted. Their aggregation also discards details, so
different activities can produce similar summaries.

UNSW-NB15 was produced in a cyber range using a mix of normal activity and
synthetic attack behavior. Its creators used Argus, Bro-IDS, and additional
feature extraction. This assignment uses the two preprocessed CSV partitions
listed by UNSW. Fields such as `dur`, `spkts`, `dbytes`, and `proto` illustrate the
mix of timing, volumes, and categorical descriptors. The partition files
contain 175,341 training flows and 82,332 test flows. [UNSW Research dataset description](https://research.unsw.edu.au/projects/unsw-nb15-dataset)

## Supervised binary classification

Supervised learning uses examples with known outcomes. Here the feature vector
describes a flow and the target `label` is 0 for normal traffic or 1 for attack
traffic. The estimator learns a mapping from features to labels by fitting on
the training subset. A held-out subset estimates how well the fitted mapping
works on rows it has not seen. This project pools all nine UNSW attack
categories into the positive class.

Model development and scoring have different roles. Candidate forest settings
are compared on an inner tuning subset. Both chosen classifiers are evaluated
on the same outer validation subset. After the settings are fixed, both
pipelines can learn from the full official training file. The official test
file then measures the finalized models. A random stratified split preserves
class proportions approximately and supports fair comparisons on shared rows.
It does not establish that observations are independent across capture periods
or systems.

## Logistic Regression and Random Forest

Logistic Regression computes a weighted sum of the input features plus an
intercept. A logistic function converts that sum to a number between zero and
one, interpreted as an estimate of attack probability. By default the model
uses a threshold of 0.5. If the threshold is lowered, more flows can be
flagged, often increasing recall at the cost of precision. The decision
boundary is linear in the transformed features. Standardizing numeric
features helps the optimizer and gives the regularization penalty a more
comparable scale across those inputs. [scikit-learn Logistic Regression](https://scikit-learn.org/1.6/modules/linear_model.html#logistic-regression)

A decision tree repeatedly splits the training rows using feature conditions.
Each leaf estimates the class proportions among the training rows that reach
it. A Random Forest fits many trees using randomized bootstrap samples and
candidate feature subsets, then averages their class probability estimates.
Trees can represent nonlinear interactions. For example, the significance of a
packet count can depend on the protocol and the state of the flow. Depth and
minimum leaf size influence how specific those rules become. A forest can
improve prediction but can also learn capture-specific patterns that transfer
poorly. [scikit-learn Random Forests](https://scikit-learn.org/1.6/modules/ensemble.html#random-forests-and-other-randomized-tree-ensembles)

## Preparing the features

The numeric features pass through a median imputer learned on the fitting
subset. The Logistic Regression pipeline then applies standard scaling, using
the same training means and scales for all subsequent data. The forest uses
numeric values without scaling because its splits depend on their order.
The three categorical features `proto`, `service`, and `state` are one-hot
encoded. For example, observed protocol values can produce separate `proto_tcp`
and `proto_udp` indicators. Missing categories use a reserved value, and an
unseen category transforms to all zeros for that field.

Fitting preprocessing on the whole dataset would use information from
evaluation rows. The pipeline fits each preprocessing step and classifier
together on the correct fitting subset. Time or row identifiers can also
encode data collection order. This project keeps `id` only for matching
submissions, and withholds `attack_cat` and `label` from all feature matrices.
[scikit-learn pipeline guidance](https://scikit-learn.org/1.6/modules/compose.html)

## Class balance and evaluation

The positive class is the majority in the supplied training CSV, with 119,341
attack records and 56,000 normal records. Attack subtypes are much more uneven.
An aggregate binary score can be driven by common subtypes even when a rare
subtype goes undetected. In a live network where most flows are normal, even a
low false-positive rate may create a large volume of alerts. Precision depends
in part on the prevalence of attacks in the traffic being scored.

| Actual class | Predicted normal | Predicted attack |
|---|---:|---:|
| Normal | True negative (TN) | False positive (FP) |
| Attack | False negative (FN) | True positive (TP) |

- **Accuracy** is the fraction of all correct decisions, `(TP + TN) / (TP + TN + FP + FN)`.
- **Precision** is the fraction of alerts that correspond to attacks, `TP / (TP + FP)`.
- **Recall** is the fraction of attacks that trigger alerts, `TP / (TP + FN)`.
- **F1** is the harmonic mean of precision and recall, `2 × precision × recall / (precision + recall)`. It gives a low score when either component is low.

Suppose 100 flows include 10 attacks. A detector finds eight of the attacks
and raises four alerts on normal flows. The confusion counts are TP = 8, FP = 4,
FN = 2, and TN = 86. Accuracy is 94%, precision is about 67%, recall is 80%,
and F1 is about 73%. The two false negatives matter because those attacks
would generate no alert from this detector and could go uninvestigated. The four
false positives also matter because they consume analyst time. The leaderboard
uses F1 for ranking and reports all four metrics to expose these tradeoffs.
[scikit-learn classification metrics](https://scikit-learn.org/1.6/modules/model_evaluation.html#classification-metrics)

The UNSW authors describe collection and benchmark evaluation in their
[2015 dataset paper](https://doi.org/10.1109/MilCIS.2015.7348942) and
[2016 evaluation paper](https://doi.org/10.1080/19393555.2015.1125974).
