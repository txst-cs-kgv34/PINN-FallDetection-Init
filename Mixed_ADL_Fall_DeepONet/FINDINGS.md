# Mixed ADL/fall DeepONet: results review
Training/evaluation complete; synthetic trajectories are candidates, with no quality GATE results.

## Executive findings

- The archive contains all **5 folds × 5 seeds × 4 physics weights = 100** completed training runs, 25 validation choices, 50 held-out evaluations (physics-selected and data-only), and 25 generation manifests. There are **6,755 generated trajectories** from training-subject contexts. All are marked `ungated`; there are no `quality/` results.
- The mixed model covers seven conditions: A08 walking, A08 TUG, A09 sit-to-stand, and A10–A13 falls. **A14 rotation is absent**. Its previously trained yaw-capable model requires a separate generation step and compatible subject partitioning before combination.
- The selected physics weight improved the validation forecast score over its same-seed data-only control in **20 of 25** fold/seed pairs. On held-out data, the average across 25 fold/seed trial means was **23.63° vs 23.80°** for θ RMSE and **42.28 vs 42.21 cm** for x RMSE (physics vs data-only). These are descriptive comparisons on repeated subject folds, not independent replications or evidence of an overall held-out benefit.
- Walking is especially difficult: the physics-selected model's mean held-out x RMSE is **104.60 cm** across fold/seed activity means. TUG is **55.61 cm**. The current results do not establish realistic non-fall generation.
- Generating all five seeds was useful for inspection but departed from the previous **two best validation seeds per fold** protocol. For the next quality GATE, retain the ten fold/seed sets below. This reduces the candidate pool to **2,702**: 1,700 fall and 1,002 non-fall trajectories. Do not select seeds based on held-out test scores or GATE outcomes.

## Data, run, and scope audit

| Item | Observed |
| --- | ---: |
| Prepared real trials | 410 |
| Prepared trial counts | A08 walking 64; A08 TUG 23; A09 sit-stand 66; A10 58; A11 64; A12 68; A13 67 |
| Preidentified exclusions | 6 |
| Completed candidate runs | 100 / 100; no diagnostic runs |
| Selected physics weights | 0.0001 in 9 pairs; 0.001 in 9; 0.01 in 7 |
| Physics-selected and data-only held-out evaluation files | 25 + 25 |
| Generated candidates across all five seeds | 6,755 |
| Generation files verified | 6,755 present, finite θ/x/time arrays, aligned lengths, strictly increasing time |
| Source partition audit | All candidates trace to their fold's training subjects; none to that fold's validation or test subjects |
| Quality GATE | Absent; all 6,755 candidates marked `ungated` |

The 6,755 files represent repeated continuations of the *same source trials* across seeds within each fold. They are not 6,755 independent real examples. The generator preserves 0.40 seconds of each real context and forecasts the rest; outputs are θ and CoM-x, not 32-joint skeletons.

## Validation-only seed selection for the next GATE

Within **each fold**, rank its five seeds by the `selected.score` in `selected_physics.json` (the lowest validation forecast MSE among nonzero physics weights). Choose the lowest two. Validation populations differ across folds, so do not rank scores globally. The data-only λ=0 arm remains a comparator, not a physics-generated source.

| Fold | Best seed index | Physics weight | Validation score | Second seed index | Physics weight | Validation score | Candidates from both |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3 | 0.01 | 1.0813 | 4 | 0.001 | 1.0930 | 526 |
| 2 | 1 | 0.0001 | 1.0099 | 3 | 0.0001 | 1.0501 | 550 |
| 3 | 2 | 0.0001 | 0.6982 | 4 | 0.01 | 0.8180 | 556 |
| 4 | 4 | 0.001 | 1.2142 | 1 | 0.001 | 1.3251 | 550 |
| 5 | 5 | 0.001 | 1.1360 | 2 | 0.01 | 1.1924 | 520 |

**Important nuance:** Fold 2, seed 3 is the second-lowest *physics* validation score, but its data-only arm scores 1.0256 versus 1.0501 for the selected physics arm. If the inclusion rule is changed to require physics to beat data-only within each seed, the top-two rule must be explicitly revised before looking at the test set or GATE. Do not silently change the criterion after seeing those outcomes.

The 2,702 selected candidates comprise: A08 walking 432, A08 TUG 138, A09 sit-stand 432, A10 380, A11 422, A12 450, and A13 448. The other 4,053 generated files can remain archived for audit; they should not enter the planned two-seed GATE or detector training merely because they were generated.

## Held-out forecast results

Means below average the per-activity RMSE reported by each of the **25 fold/seed evaluations** equally. Trial counts differ by fold; subjects recur across seeds. Lower is better. This is a forecast accuracy check against real held-out trajectories, not a synthetic motion quality score.

| Activity | Physics θ RMSE (°) | Data-only θ RMSE (°) | Physics x RMSE (cm) | Data-only x RMSE (cm) |
| --- | ---: | ---: | ---: | ---: |
| A08 TUG | 27.74 | 28.62 | 55.61 | 59.44 |
| A08 walking | 35.69 | 36.92 | 104.60 | 106.29 |
| A09 sit-stand | 13.39 | 13.62 | 18.43 | 19.46 |
| A10 backfall | 19.66 | 19.20 | 25.54 | 24.25 |
| A11 frontfall | 19.27 | 19.01 | 28.42 | 26.66 |
| A12 leftfall | 26.65 | 26.85 | 37.62 | 36.57 |
| A13 rightfall | 25.43 | 25.21 | 37.03 | 35.23 |

At the fold/seed level, physics has lower held-out mean θ RMSE in **15/25** pairs and lower x RMSE in **11/25** pairs. The ADL improvements in the table are modest, and some fall activities worsen. Thus the residual should be presented as a tested regularizer, not as a demonstrated overall improvement over data-only training.

## Preliminary generated trajectory checks

- File structure and time order passed basic checks. One step after the 0.40-second observed/forecast boundary, the 95th percentile absolute changes were about **0.55°** in θ and **0.85 cm** in x across all 6,755 trajectories. This only checks the join, not downstream plausibility.
- Among the **1,002 selected non-fall candidates**, **41** have a forecast |θ| above **90°** (27 walking; 14 TUG). None of these 41 had |θ| above 90° in the observed context. Examples include fold 3/seed 4 `S62A08T02` (136.7°) and `S62A08T03` (135.4°). Their coordinate interpretation and real-source comparison need review before acceptance; this is a screening flag, not an automatic clinical fall label.
- Selected and unselected generated walking/TUG trajectories can span metres relative to the fixed initial foot pivot. Check path displacement and θ together against the activity's source trajectories. A single fixed-pivot CartPole residual may fit less naturally during travel, turning, and sit-to-stand phases.
- This archive contains no prepared real trajectories, only their manifest, so direct per-source real-versus-generated trajectory overlays and a full physical plausibility GATE cannot be completed from this ZIP alone.

## Next experiment decisions

1. Freeze the **two-per-fold validation seed selection** above and feed only those fold/seed manifests to the ADL/fall quality GATE. Assess walking, TUG, sit-stand, and each fall direction separately, with θ/x ranges, timing, boundary continuity, source-relative displacement, diversity, and source-subject partition checks. Retain rejection reasons and provenance; do not treat `ungated` as accepted.
2. Generate A14 rotation candidates using the *separate trained A14 model* and its yaw output. For a combined fold, use only source subjects in the intersection of the A14 and mixed training partitions; these experiments share held-out test subjects but differ in validation/training partitions. Keep A14's checkpoint, fold/seed, three-channel schema, and GATE status explicit. The A14 checkpoints and synthetic candidates are not included in this archive.
3. Only after both paths pass their respective quality checks, decide on a detector input representation and augmentation ratio. Do not treat this archive's conditional θ/x outputs as full Kinect skeletons or assume that lower validation forecast MSE alone implies realistic synthetic motion.

## Reproduction notes

This review used the packaged `PACKAGE_MANIFEST.json`, `prepared/manifest.json`, `runs/fold_*/seed_*/lambda_*/selection.json`, `selected_physics.json`, `heldout_evaluation.json`, and `generated/fold_*/seed_*/candidate_manifest.json`, plus direct reads of the generated `.npz` arrays. No training or generation was rerun. Selection used only validation scores; held-out test metrics were examined afterward for reporting, not used to choose the ten sets.
