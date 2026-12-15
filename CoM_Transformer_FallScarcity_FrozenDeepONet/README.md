# Fall detector scarcity with frozen DeepONet generators

## Completed run and main result

The Sun results package contains **all 1,125 planned trained and evaluated detector runs**: five folds × five nested real-fall subject tiers × nine synthetic doses × five initialization seeds. Each checkpoint was evaluated at a fixed 0.5 threshold and a threshold selected using real validation trials. The unchanged real-only validation and test sets, scenario counts, and per-run prediction files were checked. Detailed results, fold comparisons, activity errors, and interpretation are in [FINDINGS.md](FINDINGS.md); numerical source tables are under `outputs/comparison/`.

At a fixed 0.5 threshold, the two-subject real-only condition achieved mean test trial balanced accuracy **0.924** and **10.1 false alarms per recorded ADL hour**. Adding 10% synthetic falls (20–21 synthetic windows per fold) yielded **0.927** and **24.4/hour**: sensitivity improved from **0.874 to 0.915**, but false alarms also increased. At the validation-selected threshold, the same comparison was **0.914 → 0.925** balanced accuracy and **19.4 → 18.1/hour** false alarms; that modest mean gain occurred in three of five folds. The full-ten-subject real-only reference scored **0.966** at 0.5 and **0.961** with validation calibration, so the small two-subject gain did **not** recover full-real performance. Larger 70–80% doses generally reduced balanced accuracy. These findings do not establish that synthetic falls solve real-world fall-data scarcity.

This is an exploratory detector-only study: the generators had already learned from all ten training fall subjects in each fold, even when the detector retained only two real fall subjects. The 70–80% additions do not warrant further escalation on the present evidence. See the prioritized follow-up experiments in [FINDINGS.md](FINDINGS.md), especially repeated scarcity subsets, matched real-fall oversampling, and validation-only dose selection before new held-out testing.

## Research question and scope

Does adding existing, GATE-approved synthetic falls recover held-out-subject fall detection as the number of subjects providing real training falls decreases, without increasing false alarms on real ADLs?

This is **detector-only fall-data scarcity**. The mixed V2 and aligned A14 generators remain frozen, having learned from their full permitted training partitions. Synthetic falls may come from any of the ten original training fall subjects, including subjects whose real falls are withheld from a detector scarcity tier. No generator retraining or new generation is performed. The experiment cannot claim that the entire pipeline needs only two subjects' fall data.

The five original outer folds are preserved. Within the 15-subject fall cohort each fold has 10 train, 2 validation, 3 test subjects. The existing additional ADL subjects, including older TUG subjects and S31, retain their fold assignments. Thus the complete mixed dataset has more than 15 subject IDs. Every scenario within a fold uses exactly the same real validation and test trials. No synthetic ADLs are used anywhere in this experiment.

## Data dependency and setup

Put this folder beside the previous detector experiment:

```text
PINN-FallDetection-Init/
  CoM_Transformer_FallScarcity_FrozenDeepONet/
  Mixed_ADL_A14_CoM_Transformer_GateV2_Ratios/
    data/dataset_manifest.csv
    data/dataset_info.json
    data/... trajectory .npz files ...
```

Use the **already prepared data on Sun**, not just its results ZIP (the reviewed results ZIP contains manifests but no trajectory arrays). If necessary, run the previous experiment's `prepare` command first. Its prepared dataset contains 459 real trajectories and 2,447 eligible synthetic trajectories. This code filters out every synthetic ADL and uses only the synthetic fall subset.

`prepare.py` requires the exact reviewed manifest SHA-256 in `config.json`, checks fold assignments, validates the selected arrays, and records their SHA-256 hashes. Workers verify relevant hashes again before training/evaluation. It fails if the inputs change; do not edit hashes to force a different source dataset through the checks.

## Commands on Sun

The scripts activate `$HOME/.venv/bin/activate` and export `CUBLAS_WORKSPACE_CONFIG=:4096:8`.

```bash
cd ~/PINN-FallDetection-Init/CoM_Transformer_FallScarcity_FrozenDeepONet
bash run.sh test
bash run.sh prepare
bash run_sun.sh train
bash run_sun.sh evaluate
bash run.sh compare
bash run.sh package
```

The existing environment should already provide the packages in `requirements.txt`. Keep the working CUDA-enabled PyTorch installation on Sun.

`run_sun.sh` uses one independent fold/seed worker per GPU, up to the GPUs returned by `nvidia-smi`. Each worker processes all 45 scenarios for that fold/seed sequentially. It does not detect other users' GPU utilization or reserve GPUs. A driver-query failure stops launch.

```bash
# Restrict to GPUs allocated/available to you:
SUN_GPU_IDS=0,1,2,3 bash run_sun.sh train
SUN_GPU_IDS=0,1,2,3 bash run_sun.sh evaluate

# Run only seed VALUES 11 and 22 on all five folds:
bash run_sun.sh train 11 22
bash run_sun.sh evaluate 11 22

# Run one exact scenario locally or on a single GPU:
bash run.sh train --folds 1 --seeds 11 --subjects 2 --percentages 20 --device cuda
bash run.sh evaluate --folds 1 --seeds 11 --subjects 2 --percentages 20 --device cuda
```

Completed training runs with matching inputs are skipped on rerun. Interrupted runs restart that scenario from the matched initialization; they do not resume optimizer state midway through an epoch. Evaluation can be rerun from checkpoints. To change the protocol after training, use a new experiment folder; incompatible completed runs are rejected. Training, evaluation, comparison, and packaging are separate commands. There is no `generate` stage because the synthetic pool is frozen.

## Scenario definitions

- Real fall subject tiers: **10, 8, 6, 4, 2**.
- Synthetic doses: **0, 10, 20, 30, 40, 50, 60, 70, 80%** of that fold's full-ten-subject real fall count.
- Synthetic count: `floor(percent * full_real_falls / 100 + 0.5)` (round half up).
- All real training ADL trials are retained unchanged at every tier/dose.
- A single deterministic nested subject ordering is created per fold using subset seed 31415 plus the zero-based fold index. The smallest two-subject group must cover all five fall activities; larger tiers add subjects from that order.
- Synthetic selection uses a separate seed (27182 plus fold index), activity proportions guided by the full real fall pool, and visits source families before choosing a second variant from the same family. If an activity pool is exhausted, remaining quota is allocated among available activities. Exact activity counts are saved, rather than claiming equal activity balance.
- Higher synthetic doses contain all candidates selected at lower doses. For a given fold and dose, the synthetic selection is identical across all real scarcity tiers and model seeds.
- Synthetic candidates are unique sample IDs within the selected pool; they remain correlated variants of real source families. Unique candidate count is not independent subject diversity.
- Model seeds: **11, 22, 33, 44, 55**. The default experiment has **225 scenario manifests × 5 seeds = 1,125 training runs**. Two threshold evaluations reuse each checkpoint; they do not double the training runs.

The dose is not the synthetic fraction of the resulting dataset. For example, 40 real falls plus 120 synthetic falls means 75% of the selected fall pool is synthetic, even though its dose is 60% relative to a 200-fall reference pool.

## Windowing and optimization

The inherited detector architecture is unchanged: theta/x inputs at 30 Hz, 64-frame windows, 32-dimensional compact Transformer, two layers and four attention heads. Each fall trajectory supplies **one final window**. ADLs use stride 32; at training time up to four evenly spread windows per ADL trial are retained, as in the previous experiment. All validation/test ADL windows are evaluated. Short sequences are left-padded and masked.

“100% real ADLs” means all real ADL trials remain available, with this same four-window training cap in every scenario. It does not mean every possible overlapping training ADL window is used.

The previous 30-fall/30-ADL batch quotas are removed. Batches now draw uniformly from the selected window pool, with replacement, for **32 steps × 60 windows per epoch**. Synthetic windows are additive pool entries. Actual real-fall/synthetic-fall/real-ADL draw counts are logged per epoch. This is a fixed optimizer-update budget per epoch; early stopping means completed epochs can differ. Pool composition determines expected class frequency; batches are not forced to be balanced. This recorded-data frequency is not a claim about real-world fall prevalence.

Training uses the same maximum 60 epochs, patience 12, learning rate 0.0005, AdamW, and unweighted binary cross-entropy across all cells. Scaling uses only allowed real training data: fixed real ADLs plus retained real falls. It is identical across doses within a subject tier and cannot use excluded real falls. Initialization is paired by model seed and its hash is recorded.

## Evaluation and comparisons

The lowest real-validation window BCE checkpoint is evaluated. Two operating thresholds are reported:

1. Fixed threshold **0.5**.
2. Threshold maximizing **real-validation trial balanced accuracy**, with ties favoring the threshold closest to 0.5 (the inherited rule).

The threshold is never selected on test data. Trial probability is the maximum of its evaluated window probabilities. `trial_auprc` and `window_auprc` are **average precision**, computed with sklearn's `average_precision_score`, not trapezoidal PR area.

Reports include trial/window precision, recall, F1, AUROC, average precision, balanced accuracy and false-positive rate. False alarms count the starts of consecutive positive ADL-window runs separately within each trial. Rate = alarm events / sum of recorded ADL trial durations in hours. Overlapping windows do not multiply the duration. Reported duration uses the existing prepared clip metadata; it is not continuous home-monitoring exposure. The count, duration and rate are all saved. At each threshold, subject/activity confusion counts are also saved.

`compare.py` checks that all 1,125 runs are evaluated. It writes:

- `all_runs.csv`: both thresholds for every checkpoint.
- `fold_means.csv`: optimization seeds averaged within fold.
- `summary.csv`: mean, SD and fold count across those fold means.
- `paired_differences.csv`: each condition minus its same-tier 0% synthetic baseline, paired by fold/seed/threshold rule.
- `full_real_reference.csv`: each condition minus the 10-subject 0% reference.
- Dose curves for balanced accuracy, sensitivity and false alarms/hour.
- `STATUS.json`: completion status and missing runs.

Positive metric differences mean the augmented value is larger; larger false-alarm/FPR values are worse. SD is not a confidence interval. No significance claim is made from treating seeds or overlapping windows as independent subjects. For diagnostic incomplete output only: `bash run.sh compare --allow-partial`; its status explicitly marks incomplete comparisons.

## Interpretation limits

This is a controlled clip-classification benchmark using recorded laboratory motion. It does not demonstrate prospective real-world fall detection. Fall windows are selected at the known trial endpoint. Earlier studies already examined this test cohort; further conclusions should be described as exploratory rather than a pristine final benchmark.

One nested subject subset per fold is used by default. Five model seeds capture optimization variability, not all variability in which two/four subjects were chosen. A later sensitivity study should repeat subset selections in separate experiment folders. Changes in class composition can help or harm sensitivity and false alarms; the paired baseline and both thresholds expose those effects, but an equal-budget real-fall oversampling control would be needed to isolate synthetic diversity from reweighting effects.

A synthetic condition is useful only if it improves the chosen detection outcome without an unacceptable false-alarm increase. Do not select a winning dose from test results and present it as independently validated.

## Files to share after the run

`bash run.sh package` creates `CoM_Transformer_FallScarcity_FrozenDeepONet_Results.zip` containing code, configuration, scenario manifests, data hashes, histories, prediction CSVs, metrics, comparisons and logs. It excludes source trajectory arrays and checkpoints by default, keeping the review package smaller. Keep checkpoints on Sun for reevaluation. To include checkpoints: `bash run.sh package --include-checkpoints`.

## Exact planned counts from the reviewed manifest

The following tables list every fold/tier/dose combination. Each cell is **real fall windows + unique synthetic fall windows**. The real ADL trial/window counts above each table are added to every cell. `prepared/scenario_counts.csv` is regenerated and verified by `prepare` on Sun; `planned_scenario_counts.csv` records the counts used for these README tables.


### Fold 1

Full reference: 197 real fall windows. Fixed real ADLs: **98 trials / 390 training windows**.

| Real fall subjects | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 197 + 0 | 197 + 20 | 197 + 39 | 197 + 59 | 197 + 79 | 197 + 99 | 197 + 118 | 197 + 138 | 197 + 158 |
| 8 | 154 + 0 | 154 + 20 | 154 + 39 | 154 + 59 | 154 + 79 | 154 + 99 | 154 + 118 | 154 + 138 | 154 + 158 |
| 6 | 108 + 0 | 108 + 20 | 108 + 39 | 108 + 59 | 108 + 79 | 108 + 99 | 108 + 118 | 108 + 138 | 108 + 158 |
| 4 | 67 + 0 | 67 + 20 | 67 + 39 | 67 + 59 | 67 + 79 | 67 + 99 | 67 + 118 | 67 + 138 | 67 + 158 |
| 2 | 38 + 0 | 38 + 20 | 38 + 39 | 38 + 59 | 38 + 79 | 38 + 99 | 38 + 118 | 38 + 138 | 38 + 158 |

Nested subject order (first N retained): `S45, S49, S56, S48, S59, S34, S63, S55, S32, S43`.

### Fold 2

Full reference: 209 real fall windows. Fixed real ADLs: **95 trials / 378 training windows**.

| Real fall subjects | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 209 + 0 | 209 + 21 | 209 + 42 | 209 + 63 | 209 + 84 | 209 + 105 | 209 + 125 | 209 + 146 | 209 + 167 |
| 8 | 164 + 0 | 164 + 21 | 164 + 42 | 164 + 63 | 164 + 84 | 164 + 105 | 164 + 125 | 164 + 146 | 164 + 167 |
| 6 | 128 + 0 | 128 + 21 | 128 + 42 | 128 + 63 | 128 + 84 | 128 + 105 | 128 + 125 | 128 + 146 | 128 + 167 |
| 4 | 84 + 0 | 84 + 21 | 84 + 42 | 84 + 63 | 84 + 84 | 84 + 105 | 84 + 125 | 84 + 146 | 84 + 167 |
| 2 | 41 + 0 | 41 + 21 | 41 + 42 | 41 + 63 | 41 + 84 | 41 + 105 | 41 + 125 | 41 + 146 | 41 + 167 |

Nested subject order (first N retained): `S30, S49, S45, S32, S63, S59, S56, S44, S34, S62`.

### Fold 3

Full reference: 211 real fall windows. Fixed real ADLs: **99 trials / 394 training windows**.

| Real fall subjects | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 211 + 0 | 211 + 21 | 211 + 42 | 211 + 63 | 211 + 84 | 211 + 106 | 211 + 127 | 211 + 148 | 211 + 169 |
| 8 | 166 + 0 | 166 + 21 | 166 + 42 | 166 + 63 | 166 + 84 | 166 + 106 | 166 + 127 | 166 + 148 | 166 + 169 |
| 6 | 123 + 0 | 123 + 21 | 123 + 42 | 123 + 63 | 123 + 84 | 123 + 106 | 123 + 127 | 123 + 148 | 123 + 169 |
| 4 | 87 + 0 | 87 + 21 | 87 + 42 | 87 + 63 | 87 + 84 | 87 + 106 | 87 + 127 | 87 + 148 | 87 + 169 |
| 2 | 46 + 0 | 46 + 21 | 46 + 42 | 46 + 63 | 46 + 84 | 46 + 106 | 46 + 127 | 46 + 148 | 46 + 169 |

Nested subject order (first N retained): `S62, S32, S57, S43, S49, S46, S44, S63, S34, S30`.

### Fold 4

Full reference: 206 real fall windows. Fixed real ADLs: **108 trials / 432 training windows**.

| Real fall subjects | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 206 + 0 | 206 + 21 | 206 + 41 | 206 + 62 | 206 + 82 | 206 + 103 | 206 + 124 | 206 + 144 | 206 + 165 |
| 8 | 177 + 0 | 177 + 21 | 177 + 41 | 177 + 62 | 177 + 82 | 177 + 103 | 177 + 124 | 177 + 144 | 177 + 165 |
| 6 | 129 + 0 | 129 + 21 | 129 + 41 | 129 + 62 | 129 + 82 | 129 + 103 | 129 + 124 | 129 + 144 | 129 + 165 |
| 4 | 90 + 0 | 90 + 21 | 90 + 41 | 90 + 62 | 90 + 82 | 90 + 103 | 90 + 124 | 90 + 144 | 90 + 165 |
| 2 | 45 + 0 | 45 + 21 | 45 + 41 | 45 + 62 | 45 + 82 | 45 + 103 | 45 + 124 | 45 + 144 | 45 + 165 |

Nested subject order (first N retained): `S44, S62, S43, S63, S46, S57, S30, S55, S48, S56`.

### Fold 5

Full reference: 197 real fall windows. Fixed real ADLs: **101 trials / 402 training windows**.

| Real fall subjects | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 197 + 0 | 197 + 20 | 197 + 39 | 197 + 59 | 197 + 79 | 197 + 99 | 197 + 118 | 197 + 138 | 197 + 158 |
| 8 | 156 + 0 | 156 + 20 | 156 + 39 | 156 + 59 | 156 + 79 | 156 + 99 | 156 + 118 | 156 + 138 | 156 + 158 |
| 6 | 119 + 0 | 119 + 20 | 119 + 39 | 119 + 59 | 119 + 79 | 119 + 99 | 119 + 118 | 119 + 138 | 119 + 158 |
| 4 | 87 + 0 | 87 + 20 | 87 + 39 | 87 + 59 | 87 + 79 | 87 + 99 | 87 + 118 | 87 + 138 | 87 + 158 |
| 2 | 44 + 0 | 44 + 20 | 44 + 39 | 44 + 59 | 44 + 79 | 44 + 99 | 44 + 118 | 44 + 138 | 44 + 158 |

Nested subject order (first N retained): `S45, S43, S55, S46, S48, S57, S49, S59, S30, S56`.

