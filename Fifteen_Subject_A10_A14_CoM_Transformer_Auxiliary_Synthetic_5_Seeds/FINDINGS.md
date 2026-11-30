# Auxiliary synthetic-loss detector: reviewed pilot findings

Reviewed November 30, 2026. Source: completed 30-run result archive; 3 weights × 5 subject folds × 2 seeds. These are **validation diagnostics** using the original synthetic data. No test-set evaluation was performed.

## Result and decision

| Final fixed-budget validation metric (10 runs per arm) | α=0 | α=0.10 | α=0.25 |
|:--|--:|--:|--:|
| Trial balanced accuracy | **97.40%** | 94.91% | 94.82% |
| Trial sensitivity | **96.27%** | 93.75% | 93.40% |
| Trial specificity | **98.52%** | 96.08% | 96.24% |
| Trial F1 | **96.86%** | 93.54% | 93.50% |
| Trial AUROC | **98.70%** | 97.82% | 97.34% |
| False-positive events per ADL minute ↓ | **0.109** | 0.257 | 0.249 |

Both added-synthetic arms worsened the primary metric by about 2.5 percentage points. α=0.10 lost balanced accuracy in all five seed-averaged folds; α=0.25 lost in four of five, with a negligible +0.09-point gain in fold 3. Fold 5 suffered the largest drop (−6.38 and −8.22 points). Do not extend these weights to seeds 33–55 as a performance-seeking experiment. Retain α=0 as the development reference.

## Why this result is informative

All conditions used 1,920 optimizer updates, 57,600 real ADL draws, and 57,600 real fall draws per run. Initial model hashes, ordered real-example hashes, real-only scalers, and validation sample identities matched within each fold and seed. Therefore the previous loss of real-fall exposure from synthetic *replacement* does not explain the whole negative pattern: under this new fixed-budget protocol, adding the existing synthetic data still hurt validation performance. α=0.10 and 0.25 allocate 4.55% and 10% of total loss weight to synthetic BCE, respectively.

The mean selected validation thresholds were 0.539 (α=0), 0.9962 (α=0.10), and 0.9965 (α=0.25). On the saved validation trials, 90th-percentile ADL fall scores were about 0.019, 0.9962, and 0.9964. The augmented models assign high fall scores to more ADL samples; even their high validation-selected thresholds did not recover baseline specificity. These distribution summaries are descriptive, not an independent calibration experiment.

Secondary checkpoints selected by lowest validation BCE reached mean epochs 28.8, 21.6, and 20.0. Their respective validation balanced accuracy means were 98.19%, 96.77%, and 95.90%. Because checkpoint selection changes the number of real draws, these are secondary diagnostics; do not mix them with the fixed-budget primary endpoint.

## Verification and limits

All 30 saved runs have complete metrics; recomputation of validation balanced accuracy and confusion counts from saved trial predictions matched the metrics, and trial probabilities match max-pooled window scores. The supplied comparison checks matched initializations, ordered real sampling, update counts, real exposure, scalers, and validation identities. Per-fold seed means are stored in `outputs/comparison/paired_fold_deltas.csv`.

**Generator overlap remains unresolved.** All five detector folds contain synthetic trajectories from DeepONet models whose training or selection subjects overlap the detector's held-out groups. Thus validation does not support an independent generalization claim, even though the negative result is useful for deciding the development sequence. The result archive excludes model checkpoints, and raw lineage was not independently regenerated. Previous real-only test numbers used a different training schedule and should not be compared directly with these validation means.

## Next experiment

Prioritize an **aligned generator and detector split** before another performance claim. For each detector outer fold, train and select the A10–A13 and A14 generators using only permitted detector-training subjects; generate synthetic training samples only from those subjects; fit any quality thresholds without inspecting detector validation/test subjects. Audit source subject, generator training subjects, generator selection subjects, and gate calibration subjects per generated trial. Retain a genuinely untouched outer test set for final evaluation.

Given the consistent negative low-weight findings, first perform a small diagnostic of synthetic-to-real mismatch on training subjects: compare θ/x distributions, duration, amplitude, boundary behavior, and ADL score errors by activity and source. If there is a concrete mismatch to fix, rerun a limited α=0 versus α=0.10 comparison under aligned splits with validation-only selection. A physics-versus-no-physics generator study becomes meaningful after source isolation and a useful augmentation protocol are established. Do not infer that physics itself failed from this detector study.
