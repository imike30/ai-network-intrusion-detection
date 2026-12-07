# UNSW-NB15 dataset pitfalls

**Label leakage.** The binary target is `label`. The field `attack_cat` describes
ground truth, including whether the flow is normal and what attack subtype it
belongs to. A model using it could recover much of the answer from a field
that would be unavailable at prediction time. The feature allowlist excludes
`attack_cat`, `label`, and `id`. The ID is retained separately to align
competition submissions and is also excluded because row order can reflect
collection or packaging decisions.

**Preprocessing leakage.** Fitting an imputer, scaler, or encoder before
splitting exposes held-out distributions or category vocabularies to the
fitting process. Here the pipeline fits all learned transformations on the
same subset used to fit its estimator. An inner tuning split is reserved for
forest selection. The shared outer validation split is reserved for the
comparison. After configuration is fixed, the full official training
partition can be used to fit both final pipelines. The official test
partition remains separate throughout development.

**Dataset age.** UNSW-NB15 was introduced in 2015. Protocol use, encryption
prevalence, infrastructure, and attack techniques have since changed. Good
performance on the benchmark does not establish coverage of emerging attacks
or show that the learned threshold will work with modern traffic.
[UNSW Research dataset description](https://research.unsw.edu.au/projects/unsw-nb15-dataset)

**Class imbalance.** Attacks account for about 68.1% of official training rows
and 55.1% of official test rows. Even within attacks, common examples can
dominate the aggregate. The supplied test file has 18,871 Generic examples
and 44 Worms examples. Binary recall and F1 can therefore be high even if
some rare attack categories are missed. In a network with a lower attack
prevalence, the same false-positive rate can yield a higher proportion of
false alarms among all alerts.

**Dataset-generation artifacts.** A model can learn patterns tied to the
testbed, replay schedules, packet generators, or feature extractor. Values
associated with an attack generator may be predictive here without being
portable indicators of an intrusion. A random split of a fixed capture also
does not guarantee that related flows, hosts, or environments are independent
across development subsets. Feature importance describes the fitted model's
splits and cannot establish the cause of an alert.

**Generalization.** The official test metrics document transfer between two
published partitions from the same benchmark. The lower test scores compared
with development validation show that the validation estimates did not carry
over unchanged. Evaluating a real deployment would require appropriately
labeled traffic from its own networks and time periods, an assessment of
alert workload, and checks against later data. The public test labels also
make this competition an exercise in reproducibility and honest partition
use. The project is intended for coursework.
