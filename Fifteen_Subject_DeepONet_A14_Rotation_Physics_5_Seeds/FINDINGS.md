# A14 rotation physics DeepONet: completed retraining findings

**Source:** `Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip`, SHA-256 `9968ef380dfce1eb9dbfcb5dcbbb5608330eeb9f2a8d57204bd2645993e3d473`. This review is based on the supplied result files and candidate arrays, without retraining or running the complete-pass quality GATE. All model and candidate results below are **ungated**.

## Run and selection verification

- 49 prepared A14 rotation clips at 100 Hz, drawn from 13 subjects. S34 and S44 have no A14 clips, though both appear in the 15-subject split configuration.
- Five outer folds × five physics seeds = **25 full checkpoints**, each with a training selection, fold manifest, held-out summary, and the `observed_only_gradient_v2` and `mixed_young_aligned_v1` tags. The A14 training, validation and test subject lists are subsets of the corresponding mixed experiment subject lists for all five folds (as recorded in the bundled frozen mixed split snapshot).
- `select.py` ranked the five physics seeds within each fold by **lowest validation forecast MSE**. The ten stored checkpoint SHA-256 values match the selected records and generated manifests. Held-out test metrics did not select seeds.
- The fold validation/test A14 trial counts are **5/12, 7/13, 8/9, 5/5, 1/10**. In fold 1, only S62 contributes validation A14 trials because S44 has none. Fold 5 validation is just S32A14T03 (S34 has none). Fold 4's held-out A14 trials are from S32 and S49; S34 has none. These unequal and sometimes tiny partitions limit confidence in ranking and cross-fold comparisons.

## Validation-selected models and held-out forecasts

The errors below are the **A14 held-out activity means from each checkpoint's `summary.json`**, not validation scores or synthetic quality metrics. Each row summarizes the trials in its fold's test partition. Lower is better. `MSE` is the implementation's normalized forecast MSE; `θ`, `x`, and yaw columns are physical-unit forecast RMSE. Yaw is unwrapped.

| Fold | Selected seed | Validation MSE | Best epoch | Test trials | Test normalized MSE | θ RMSE (°) | x RMSE (cm) | Yaw RMSE (°) | Generated clips |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 3.0867 | 35 | 12 | 7.06 | 23.35 | 34.81 | 114.07 | 32 |
| 1 | 3 | 3.3245 | 20 | 12 | 9.09 | 27.86 | 39.95 | 122.87 | 32 |
| 2 | 1 | 3.9585 | 144 | 13 | 32.45 | 53.78 | 80.68 | 238.38 | 29 |
| 2 | 5 | 4.1875 | 71 | 13 | 10.66 | 32.66 | 46.13 | 186.09 | 29 |
| 3 | 5 | 7.7398 | 4 | 9 | 6.02 | 23.88 | 41.24 | 98.93 | 32 |
| 3 | 3 | 7.7843 | 6 | 9 | 4.63 | 21.02 | 35.90 | 102.31 | 32 |
| 4 | 4 | 4.2215 | 138 | 5 | 3.07 | 15.23 | 19.94 | 110.10 | 39 |
| 4 | 3 | 4.4336 | 138 | 5 | 5.75 | 24.23 | 35.10 | 91.55 | 39 |
| 5 | 2 | 0.8364 | 8 | 10 | 4.61 | 23.18 | 30.30 | 116.59 | 38 |
| 5 | 1 | 0.8375 | 9 | 10 | 4.85 | 23.49 | 31.01 | 116.70 | 38 |

Across these ten model summaries, the **unweighted means** are normalized MSE **8.82**, θ RMSE **26.87°**, x RMSE **39.51 cm**, and yaw RMSE **129.76°**. Their medians are 5.89, 23.68°, 35.50 cm, and 115.33°, respectively. These means give equal weight to each fold/seed summary, although the folds hold out different numbers of A14 trials. They should not be described as pooled prediction errors.

The validation ranking did not consistently predict held-out ranking: within fold 2, selected seed 1 has a lower validation MSE than seed 5, yet much higher held-out yaw RMSE (**238.38° versus 186.09°**), θ RMSE (**53.78° versus 32.66°**), and x RMSE (**80.68 versus 46.13 cm**). This is a finding about generalization, not grounds to reselect on test subjects. Fold 3 seeds reached their best validation scores at epochs 4 and 6; inspect their learning histories when assessing fit.

## Physics versus no physics: what can be compared

The **corrected A14 run** contains only physics-trained models. Its held-out summary cannot establish improvement over a no-physics model with the same `observed_only_gradient_v2` features and `mixed_young_aligned_v1` partitions. The following table makes the missing comparison explicit. The corrected physics column is an **unweighted mean across the ten selected fold/seed activity summaries**. Here normalized RMSE is computed as the square root of each model summary's normalized MSE, then averaged over those ten models; it is not the square root of the overall mean MSE.

| Corrected A14 held-out metric | Physics: top two per fold | Matched no physics | Measured improvement |
| :-- | --: | :-- | :-- |
| Normalized RMSE | 2.774 | Not run | Not estimable |
| θ RMSE (°) | 26.87 | Not run | Not estimable |
| CoM-x RMSE (cm) | 39.51 | Not run | Not estimable |
| Unwrapped yaw RMSE (°) | 129.76 | Not run | Not estimable |

### Historical, earlier-protocol A14 comparison

The earlier `Fifteen_Subject_DeepONet_A10_A13_Unified_A14_Rotation_Physics_5_Seeds.zip` (SHA-256 `9a70e2b27014d8bc59b774257277358577a2f41fa2c6913f7452b55316f99ce6`) **did** compare 25 rotation physics runs with 25 no-physics runs. Its `comparison/subject_seed_averaged_metrics.csv` pairs 13 eligible held-out A14 subjects after averaging five seeds within each subject. The table reports the mean of those 13 subject-level values; positive reduction means lower error with physics. For normalized RMSE only, I took the square root of each subject's five-seed-averaged normalized MSE before averaging across subjects, so the 4.2% reduction is descriptive and is **not** the published normalized MSE percent change (10.1%). The θ, CoM-x, and yaw rows reproduce the earlier subject-level means.

| Earlier-protocol A14 held-out metric | No physics | Physics | Error reduction with physics |
| :-- | --: | --: | --: |
| Normalized RMSE (derived as above) | 2.865 | 2.745 | 4.2% |
| θ RMSE (°) | 30.78 | 29.86 | 3.0% |
| CoM-x RMSE (cm) | 45.81 | 43.86 | 4.3% |
| Unwrapped yaw RMSE (°) | 127.77 | 120.23 | 5.9% |

These historical gains were small and not uniform across subjects. The earlier subject-level analysis reported no trajectory-error difference significant after its Holm correction; the normalized MSE, θ RMSE, x RMSE, and yaw RMSE adjusted p-values were each 1.000. The old comparison used different validation partitions and the inherited one-frame context lookahead, and averaged **all five** seeds per subject rather than selecting two validation seeds per fold. Therefore **none of these percentages applies to the corrected A14 run**. To estimate its physics contribution, train a matched no-physics arm on the same prepared trials, folds, five seeds, context features, training budget, and held-out subjects; calculate the paired subject-level metrics without choosing models on test error.

## Generated candidate audit

Generation produced exactly **ten** fold/seed directories in `generated_top2/` and **340** A14 candidate files: per fold, 64, 58, 64, 78, and 76 across two seeds. Each uses its own fold's ten A14 training subjects and retains the source trial's first 41 samples (0–0.40 s) exactly in θ, x, and yaw. The 340 files reuse the same **49 distinct real source trials** in different training folds and seeds. Treat those copies as correlated, with source subject and fold recorded; 340 is not the number of independent real motions. Durations run from 1.30 to 6.17 s (median 2.47 s).

All sampled candidate arrays were finite, and all observed prefixes matched the corresponding prepared real arrays. Exploratory comparisons to each **training source** found median future pointwise RMSE of 0.300 rad θ, 0.240 m x, and 1.321 rad yaw across the 340 candidate/source pairs. These are descriptive reconstruction checks, not held-out performance or GATE normalized RMSE/DTW. At the observed-to-generated boundary, the median first-step absolute differences were 0.00055 rad θ, 0.00046 m x, and 0.00459 rad yaw; a small first step alone does **not** establish all four boundary metrics or acceleration continuity.

For yaw, 89/340 generated continuations had a net post-boundary rotation direction opposite to the matched real source trial (88/318 among trials with at least 30° real post-boundary displacement). The median absolute final yaw error against its own source was 114.74°, and the 90th percentile was 282.01°. The maximum generated absolute post-boundary yaw displacement was 649.67°. This indicates that yaw direction, magnitude, unwrapping, and diversity require specific inspection; some valid synthetic motions may differ from their real conditioning source, so these counts are **review flags rather than pass/fail decisions**. The preserved observed segment of S49A14T04 already contains a roughly 53.58° single-sample yaw step; it occurs in eight candidates and needs source-level review before attributing it to generation.

## Interpretation and next decision

The corrected context feature construction removes the one-frame future lookahead consistently across training, evaluation and generation; the rotation physics residual and model architecture remain as documented. The archive confirms the new protocol was used in the recorded run, but it contains no controlled, split-matched old-versus-new comparison. Do not infer that the correction improved accuracy solely from these numbers. Likewise, validation-selected physics models cannot establish an advantage over data-only A14 models because this archive does not contain a matched data-only A14 arm.

**Gate status: no A14 synthetic clip is approved.** Next apply the agreed complete-pass rule to every candidate: all four boundary continuity metrics; normalized RMSE **and** normalized DTW shape metrics; and at least five of six kinematic metrics. Fit thresholds only from the appropriate real training partitions, keep fold/seed/source-trial provenance, and include A14-specific yaw direction, unwrapped rotation, source discontinuity, and displacement reviews. Use only clips that pass the full rule in downstream augmentation, preserving subject-disjoint evaluation. The archived `MIXED_SPLITS.json` matches the bundled A14 folds but is a frozen snapshot; recheck it against the actual mixed rerun before combining the two generators.
