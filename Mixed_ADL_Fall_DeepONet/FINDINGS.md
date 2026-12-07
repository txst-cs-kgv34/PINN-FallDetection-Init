# Mixed fall and ADL planar DeepONet: completed past-only rerun

**Source:** `Mixed_ADL_Fall_DeepONet_Results(1).zip`, SHA-256 `e87b52bfcaadf0938a71e2ca32f43f4fe7a2b8876983796cd64f91156281d217`. This analysis uses the supplied checkpoint records, real held-out evaluation JSON, generation manifests, and generated arrays. It does not run the synthetic quality GATE. All candidates are **ungated**.

## Completeness and provenance

- `prepared/manifest.json` lists **410** included trials: younger walking 64, older TUG 23, sit/stand 66, A10 58, A11 64, A12 68, A13 67. Six excluded trial IDs are listed in `config.json`. The archive includes the source manifest but omits prepared real `.npz` arrays and original skeleton CSVs.
- There are **100 completed training runs** (five folds × five seeds × weights 0, 0.0001, 0.001, 0.01), **100 checkpoints**, **25 selected nonzero physics weights**, and **50 held-out evaluations** (physics and data-only). None is marked diagnostic. Every run and evaluation examined uses `observed_only_gradient_v2`; training records agree on the source manifest SHA-256 `3de87e26e8c78ce9d62a332443a88ec0d853a821e2c727e2155ce22b8f095b7b` and subject partitions within matched arms.
- The five trained physics seeds per fold were ranked by validation forecast MSE only. The selected physics checkpoint digests match both `runs/selected_physics_seeds.json` and their generated manifests. Evaluation of held-out subjects did not decide the generation seeds. Among all 25 matched fold/seed choices, the nonzero physics arm had lower validation MSE than its weight-0 counterpart in **23/25** cases. This validation comparison is optimistic because the physics weight was selected on that same validation set; the independent held-out comparison follows below.

| Fold | Top two physics seeds (weight) | Validation MSE (same order) | Generated files |
| ---: | :-- | :-- | ---: |
| 1 | 4 (0.01), 3 (0.01) | 1.0859, 1.1138 | 526 |
| 2 | 3 (0.01), 1 (0.0001) | 1.0032, 1.0157 | 550 |
| 3 | 2 (0.001), 4 (0.001) | 0.7063, 0.8175 | 556 |
| 4 | 4 (0.001), 1 (0.001) | 1.1886, 1.3077 | 550 |
| 5 | 4 (0.01), 3 (0.01) | 1.1910, 1.2026 | 520 |

Across all 25 seed choices, the chosen weights were 0.0001 in 6 runs, 0.001 in 11, and 0.01 in 8. Each fold has its own held-out subjects; generation draws **only training subjects**.

## Real held-out forecast: selected generators versus matched data-only seeds

The comparison pairs each of the **ten validation-selected physics fold/seed checkpoints** with its own `λ=0` checkpoint, tested on the **same held-out real trials**. The table averages the per-trial RMSEs within each activity across these selected pairs. Each distinct held-out trial occurs twice, once for each selected seed in its fold. The `n` column counts those paired trial predictions, not independent trials or subjects. Δ is `100 × (physics − data-only) / data-only`; **negative means lower error with physics**. These are forecast errors after the 0.40 s observed context, before the generation bridge; they are not synthetic GATE scores.

| Activity | Paired predictions n | θ data-only (°) | θ physics (°) | θ Δ | x data-only (cm) | x physics (cm) | x Δ |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| Older TUG | 46 | 29.62 | 27.71 | −6.5% | 59.31 | 55.45 | −6.5% |
| Younger walking | 128 | 34.70 | 35.82 | +3.2% | 102.43 | 101.65 | −0.8% |
| Sit/stand | 132 | 12.98 | 12.96 | −0.2% | 19.95 | 20.91 | +4.8% |
| A10 backfall | 116 | 18.20 | 19.38 | +6.5% | 22.68 | 24.83 | +9.5% |
| A11 frontfall | 128 | 19.00 | 20.53 | +8.1% | 26.54 | 32.03 | +20.7% |
| A12 leftfall | 136 | 26.51 | 26.18 | −1.3% | 36.58 | 38.30 | +4.7% |
| A13 rightfall | 134 | 24.85 | 25.31 | +1.8% | 34.89 | 37.13 | +6.4% |

The selected models' activity-macro means (equal weight to each of seven activities) are **23.69° versus 23.98° θ RMSE** and **43.20 versus 44.33 cm x RMSE**, data-only versus physics. This is 1.2% higher θ error and 2.6% higher x error with physics by that aggregation. The held-out results therefore do **not** show a general trajectory-accuracy improvement from physics. TUG benefits on both axes, but A10 and particularly A11 worsen. Walking x RMSE remains high (around 1 m in both arms), warranting its own trajectory/coordinate review. The older TUG test set spans five subjects and 23 distinct trials, so avoid treating 46 seed-level predictions as 46 people.

For context, across **all 25** matched physics/data-only fold/seed pairs, the activity-macro θ means are 24.09° versus 24.00° and x means 43.78 versus 43.97 cm. Thus the top-two validation selection changes the descriptive held-out comparison. The archive contains held-out θ and x RMSE per trial but **no held-out normalized RMSE/DTW or physics residual table**. Validation MSE cannot substitute for those held-out or GATE metrics. No uncertainty interval or paired subject-level significance test is asserted here; seed copies and unequal activity counts would need appropriate grouping.

## Synthetic generation audit

Exactly **ten** fold/seed manifests hold **2,702** generated planar `.npz` files from the selected physics checkpoints. Their per-activity counts are A08 TUG 138, A08 walking 432, A09 sit/stand 432, A10 380, A11 422, A12 450, A13 448. In total, **1,700 fall** and **1,002 non-fall** files reuse **410 distinct source trials** across folds/seeds. Candidate subjects match the relevant model's training partition, activity labels agree with the prepared manifest, all manifest references exist, and every candidate is labeled `ungated`.

All 2,702 candidate arrays inspected had finite θ/x/time values, equal channel lengths, increasing timestamps, and more than 41 frames. Their durations range from 0.90 to 14.20 s (median 4.13 s). The median absolute difference from observed frame 40 to generated frame 41 is 0.00060 rad θ and 0.00054 m x; maximum differences are 0.02589 rad and 0.01920 m, respectively. These are *one-step descriptive checks*, not the four boundary-continuity tests. The package has no real prepared arrays, so observed-prefix identity, real-versus-generated shape, and the required normalized RMSE/DTW cannot be checked from this archive alone.

Walking deserves special review: 163 of 432 walking candidates have negative net post-context x displacement, and 14 exceed 2 m in that negative direction. Direction must be interpreted against each source's aligned frame and full walk/turn path before labeling these as errors. The largest absolute walking reverse displacement is about 2.95 m. Sit/stand phase completion and older TUG turnaround likewise require checks beyond planar file integrity. The generated outputs are θ and CoM-x continuations, not 32-joint skeletons; A14 rotation/yaw remains a separate generator.

## Decision for the next experiment

**No candidate is approved for detector training yet.** Run the agreed complete-pass quality GATE separately by activity and fold: all four boundary metrics; normalized RMSE **and** normalized DTW shape metrics; and at least five of six kinematic metrics. Fit thresholds using the proper real training partitions, retain the original subject/trial/fold/seed lineage, and report pass rates separately for fall and each ADL. Examine walking x direction and magnitude, TUG phases, sit/stand transitions, and any source artifacts. Keep the corrected mixed results separate from the old one-frame-lookahead experiment when claiming improvements. Before combining A14 candidates, verify its aligned young-subject partitions and the actual mixed preparation manifest rather than relying solely on frozen snapshots.
