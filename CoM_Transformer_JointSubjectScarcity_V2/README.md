# Class-balanced joint-subject-scarcity V2

## Question and design

Does adding quality-GATE-passed synthetic **fall** trajectories help the CoM transformer classify real held-out falls when fewer *young subjects* supply both real training falls and real training ADLs? This changes the prior detector scarcity experiment: both real classes now shrink together. The DeepONet generators are frozen. This is a **detector training scarcity** study, not a claim that DeepONet itself learned from only two subjects.

The eight available young ADLs are **A01, A02, A03, A05, A06, A07, A08 walking, A09 sit/stand**. A04 has no young trials. Older-subject A08 TUG and every synthetic ADL are excluded. We retain S59 as a fall subject with zero young ADLs. S31 has young ADLs but no falls, so it never fills a training fall-subject tier; if assigned to validation or test, its real ADLs remain in that fixed evaluation split. The audit lists 540 usable young ADL trials, including the 130 existing A08/A09 trials. Previously excluded and malformed trials are not prepared.

Five outer folds retain the original generator/detector subject partition: for the 15 fall subjects, ten train, two validation, and three test in each fold. Additional S31 ADLs follow their original fold assignment. The detector uses the same real-only validation and real-only test examples for all 55 scenarios and all five seeds **within a fold**. These evaluation subjects differ across the five folds. No synthetic data enter either evaluation split. A fold's source generator was trained only on that fold's original training partition; the synthetic fall pool can include source subjects whose real trials are withheld at a smaller detector tier.

| Fold | Fall training subjects (ten, in original pool) | Fall validation subjects | Fall test subjects | S31 young ADLs |
| ---: | --- | --- | --- | --- |
| 1 | S43, S55, S63, S59, S56, S49, S48, S45, S34, S32 | S44, S62 | S57, S46, S30 | Train |
| 2 | S30, S62, S63, S59, S56, S49, S45, S44, S34, S32 | S57, S46 | S55, S48, S43 | Train |
| 3 | S43, S57, S62, S63, S49, S46, S44, S34, S32, S30 | S55, S48 | S45, S59, S56 | Test |
| 4 | S43, S55, S57, S62, S63, S56, S48, S46, S44, S30 | S45, S59 | S34, S32, S49 | Validation |
| 5 | S43, S55, S57, S59, S56, S49, S48, S46, S45, S30 | S34, S32 | S44, S62, S63 | Train |

S31 is **excluded from every training tier**, including folds where its original partition is train, because tiers are defined by subjects who have real falls. It remains available as a real-only evaluation ADL subject in folds 3 and 4. S59 contributes no real ADLs anywhere.

## What a scenario contains

Within each fold a deterministic, nested order chooses 10, 8, 6, 4, or 2 real fall subjects. Both the real falls and young ADLs of just those selected subjects enter detector training. Synthetic falls are then **added**, using 0, 10, 20, ..., 100% of the full ten-subject **real fall trial count** for that fold, rounded to the nearest integer. A 100% addition keeps all selected real falls; it is **not** a synthetic-only condition or a claim that 100% of training draws are synthetic. Candidate selection is nested across doses and shared across tiers within a fold. Every candidate passed the prior complete-pass GATE and carries its original fold and source subject. Eligibility is a metric gate, not a guarantee of realistic human motion.

| Fold | Full ten-subject falls | Ten-subject young ADLs | Two-subject falls | Two-subject young ADLs | 100% added synthetic falls |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 197 | 327 | 38 | 76 | 197 |
| 2 | 209 | 315 | 41 | 64 | 209 |
| 3 | 211 | 361 | 46 | 71 | 211 |
| 4 | 206 | 370 | 45 | 80 | 206 |
| 5 | 197 | 327 | 44 | 79 | 197 |

The underlying trial pools are **not class-balanced**. Each training batch has exactly **30 fall and 30 ADL windows**, sampled with replacement from its scenario's pools. The fall half includes both real and added synthetic falls in proportion to their available windows. There are 32 batches per epoch; a trial may be drawn more than once. The saved training history records actual real-fall, synthetic-fall, and real-ADL draws. At 100% addition, the synthetic share of fall draws is about 50% at the ten-subject tier and approximately 82–85% at the two-subject tier. The detector does not receive an activity code or a synthetic flag as a feature.

Each real or synthetic fall contributes its **final 64-frame window**. Training ADLs contribute up to four 64-frame windows at 32-frame stride per trial; validation/test ADLs use all windows. Input features are 30 Hz `theta_rad` and forward `x_m`; a scaler is fit only to the selected real training trajectories in each scenario. We preserve the existing CoM transformer architecture, optimizer, checkpoint criterion, and five initialization seeds. Total: **5 folds × 5 subject tiers × 11 additions × 5 seeds = 1,375 runs**. See `audit_reference/planned_trial_counts.csv` for every fold/tier/addition trial target; `prepared/scenario_counts.csv` is the authoritative count after preparation.

## Source folders and preparation

Place this folder under `PINN-FallDetection-Init`, beside:

```text
Mixed_ADL_A14_CoM_Transformer_GateV2_Ratios/data/
ADLSamples/S##_ADLSamples/S##A##T##.csv
human_subjects_demographics.csv
CoM_Transformer_JointSubjectScarcity_V2/
```

The previous **prepared data folder with `.npz` trajectories** is required; its results ZIP alone does not contain the arrays. `build_data.py` verifies the reviewed source manifest SHA-256, the frozen fold assignments, and each new raw ADL file's SHA-256 from `audit_reference/trial_audit.csv`. It reuses the existing real A08/A09 and all real/synthetic fall arrays via hard links when possible (otherwise copies them). A01–A03 and A05–A07 use the same anthropometric CoM proxy, initial fixed camera-vertical/body-forward frame, initial foot-midpoint pivot, and 100 Hz → 30 Hz interpolation as the mixed preparation. Gender is read from the repository demographic CSV. A new `data/` directory is created; `build` deliberately refuses to overwrite one. Keep that directory on Sun for training, as it is omitted from the results ZIP.

Run in this order on Sun:

```bash
cd ~/PINN-FallDetection-Init/CoM_Transformer_JointSubjectScarcity_V2
bash run.sh build
bash run.sh test
bash run.sh prepare
bash run_sun.sh train
bash run_sun.sh evaluate
bash run.sh compare
bash run.sh package
```

`run.sh` and `run_sun.sh` activate `$HOME/.venv/bin/activate`, set `CUBLAS_WORKSPACE_CONFIG=:4096:8`, and require the Python packages in `requirements.txt`. `run_sun.sh` discovers visible GPUs through `nvidia-smi`; optionally set `SUN_GPU_IDS=0,1,2,3` (use the indices visible on your Sun session). It distributes the 25 fold/seed jobs over the selected GPUs. Each job runs its 55 scenarios in sequence; completed training runs are skipped on restart. For a smaller GPU batch, use `SUN_GPU_IDS=0,1 bash run_sun.sh train 11 22` and later run the remaining seeds. You may use `python train.py train --folds 1 --seeds 11 --subjects 2 --percentages 0 10 50 100 --device cuda` to check a subset first. Evaluation takes the same selectors. Complete all runs before `compare` (or use `python compare.py --allow-partial` for a clearly labeled diagnostic).

`bash run.sh package` writes `CoM_Transformer_JointSubjectScarcity_V2_Results.zip`, including code, audit, plans, logs, metrics, predictions, and comparisons; it excludes the large prepared trajectory directory and model checkpoints by default. `bash run.sh package --include-checkpoints` adds checkpoints. Share the results ZIP for analysis.

## Evaluation and interpretation

The best checkpoint minimizes **real validation window loss**; the alternate decision threshold maximizes real validation trial balanced accuracy. Both the fixed 0.5 threshold and the actual validation-selected numeric threshold are saved. Test results include accuracy, fall recall, precision, F1, PR-AUC, **TP/TN/FP/FN counts**, false-positive rate `FP/(FP+TN)`, false-negative rate `FN/(FN+TP)`, and alarm events per recorded ADL hour. At trial level a real ADL is a false positive if any evaluated window reaches the threshold; a real fall is a false negative if its final window falls below threshold. The event/hour measure counts transitions into positive predictions across a real ADL trial's ordered windows. Do not confuse trial counts, window counts, and events/hour.

The primary comparison is each addition against **0% at the same fold, subject tier, and seed** on the same real test set. The ten-subject 0% condition provides a separate full-real reference. Treat the five folds as the main units for uncertainty; five seeds in the same fold are repeated fits, not 25 independent test populations. Because only one nested subject order is used per fold and the frozen generators saw all ten original training fall subjects, gains cannot establish that an independently trained two-subject generator would work. Select any follow-up dose using validation or a new evaluation, never by optimizing on the reported real test results.

## Completed Sun run and presentation metrics

The supplied results package contains **1,375/1,375 evaluated runs** with no missing cells. The real-only baseline has the highest mean held-out **trial F1 at the fixed 0.5 threshold in every subject tier**. Synthetic falls usually increase fall recall at 0.5 but also increase false-positive real ADL trials. At two subjects, the 0% → 20% comparison changes mean trial F1 **89.4% → 86.8%**, mean FP/test set **6.72 → 13.92**, and mean FN/test set **6.40 → 3.60**. At ten subjects, the 0% → 100% comparison changes F1 **96.1% → 85.7%** and FP **2.24 → 18.28**. Counts are means per real fold test set of **157–187 trials**, including **100–119 ADLs and 57–68 falls**; they are not percentages.

The validation-selected threshold maximizes **balanced accuracy on real validation trials**, separately for each fold, seed, and scenario. It often suppresses synthetic-associated false positives while raising missed falls. The two-subject/20% cell has a tuned mean F1 of **88.6%**, versus **86.9%** for its own tuned 0% baseline, but fold-mean F1 improved in only **two of five folds** and remains below the fixed-0.5 two-subject real-only F1 of **89.4%**. Its tuned thresholds vary substantially: **median 0.719, Q1–Q3 0.422–0.954** across 25 runs. Do not apply the median as a replacement threshold; use each run's recorded value. No single universal tuned threshold was used.

See `FINDINGS.md` for the fold-level interpretation, fall/ADL error breakdown, protocol limits, and next controls. Slide-ready, trial-level tables are saved in `outputs/comparison/PPT_test_metrics_by_scenario.csv`, exact threshold values in `PPT_validation_thresholds_by_run.csv`, paired fold differences in `PPT_paired_fold_deltas.csv`, and activity error counts in `PPT_activity_errors.csv`. Use these tables with the original predictions, not window accuracy as a substitute for trial classification.
