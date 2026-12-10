# Mixed ADL/A14 complete-pass GATE V2: Sun result review

Reviewed the supplied `Mixed_ADL_A14_CompletePass_Gate_V2_Results.zip` (SHA-256 `140de007535e153907150b7a16d06be84a72a20885463b6ff3eadd5f7185503e`). It is a **quality-report-only** package: it contains gate code, calibration, candidate decisions, and 40 summary rows, but **no real or synthetic trajectory arrays and no detector placement manifests**. Signal metrics cannot be independently recalculated from this ZIP alone.

## Coverage and decision audit

All **3,042** candidate keys are unique by fold/activity/trial/seed: **2,702 mixed V2 planar** candidates and **340 separate A14 rotation** candidates, across five folds and two validation-selected physics seeds per generator/fold. There are 40 activity/fold calibration rows and no recorded processing errors. Recomputing all 12 metric comparisons from the recorded metric values and activity/fold limits, then applying the **all 4 boundary, both normalized RMSE and normalized DTW, and at least 5 of 6 kinematic** rule reproduces every complete-pass decision, detector-eligible flag, and summary count.

| Activity | Candidates | Complete pass | Detector eligible | Eligible rate |
| :-- | --: | --: | --: | --: |
| Older TUG | 138 | 49 | 49 | 35.5% |
| Younger walking | 432 | 323 | 323 | 74.8% |
| Sit/stand | 432 | 334 | 334 | 77.3% |
| A10 back | 380 | 330 | 330 | 86.8% |
| A11 front | 422 | 395 | 395 | 93.6% |
| A12 left | 450 | 423 | 423 | 94.0% |
| A13 right | 448 | 415 | 415 | 92.6% |
| A14 rotate | 340 | 309 | 178 | 52.4% |
| **Total** | **3,042** | **2,578** | **2,447** | **80.4%** |

The overall **complete-pass rate is 84.7% (2,578/3,042)**; the final table percentage is the lower **detector-eligible rate**, after A14 yaw holds. These are candidate copies across folds and seeds, not independent subjects or unique source trials. Within mixed activities, the three ADLs pass **706/1,002 (70.5%)**, and A10–A13 pass **1,563/1,700 (91.9%)**.

### Fold-level complete passes

Each cell is `complete passes / candidates`. The final column shows A14 detector eligibility after yaw review.

| Fold | TUG | Walk | Sit/stand | A10 | A11 | A12 | A13 | A14 complete | A14 eligible |
| --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| 1 | 13/24 | 61/80 | 86/92 | 66/70 | 75/82 | 85/90 | 81/88 | 58/64 | 27/64 |
| 2 | 7/26 | 55/80 | 78/84 | 74/82 | 86/90 | 88/92 | 93/96 | 55/58 | 32/58 |
| 3 | 5/32 | 56/80 | 53/86 | 80/88 | 86/90 | 84/88 | 82/92 | 61/64 | 31/64 |
| 4 | 8/32 | 74/96 | 42/88 | 44/70 | 78/82 | 88/94 | 82/88 | 70/78 | 53/78 |
| 5 | 16/24 | 77/96 | 75/82 | 66/70 | 70/78 | 78/86 | 77/84 | 65/76 | 35/76 |

TUG is weakest in fold 3 (**5/32**) and fold 4 (**8/32**). Sit/stand also falls sharply in folds 3 (**53/86**) and 4 (**42/88**); A10 reaches **44/70** in fold 4. Eligible *distinct* TUG source trials number only **5 in fold 2 and 5 in fold 3**: two passing seeds from one source do not create two independent source trials.

## Failure patterns and A14 holds

Failure blocks can overlap for a candidate. TUG has **73** kinematic-block failures, **28** shape-block failures, and **10** boundary-block failures; its most common individual failures are CoM-x acceleration RMSE (**89**) and jerk RMSE (**65**). Walking has **103** kinematic-block failures, including **105** individual θ acceleration failures. Sit/stand has **87** boundary-block failures, including **64** θ velocity-gap and **52** CoM-x velocity-gap failures. A10 has **25** shape-block failures, mainly normalized DTW (**25**). These numbers measure agreement with the chosen real-trained limits, not clinical plausibility.

A14 retains its separate rotation generator. Its **309/340** complete passes fall to **178/340** detector-eligible after yaw review. Across all A14 candidate copies, **78** have a >30° one-frame source yaw step and **88** reverse the source's substantial net yaw direction; **18** have both flags. Their union includes **131 complete-pass candidates held for review**. A14 yaw enters shape and kinematics; the four boundary checks remain θ/x. The holds are additional to the complete-pass rule.

## Comparison with the earlier V1 gate

V1 and V2 reports have **identical 40 calibration entries and identical 410 mixed real-array SHA-256 entries**. Both report the same A14 input archive SHA-256 (`9968ef380dfce1eb9dbfcb5dcbbb5608330eeb9f2a8d57204bd2645993e3d473`) and identical A14 decisions. V2's recorded mixed-results SHA-256 (`235083bd8646bd7b209da8fd03455b382dbb47ae36cf3e76c908adaa9c3e6632`) matches the supplied mixed V2 archive. V1 and V2 select different mixed seeds in some folds, so the table compares aggregate **gate yield**, not paired predictions for every candidate.

| Activity | V1 complete pass | V2 complete pass | Change |
| :-- | --: | --: | --: |
| Older TUG | 61/138 | 49/138 | −12 |
| Younger walking | 345/432 | 323/432 | −22 |
| Sit/stand | 362/432 | 334/432 | −28 |
| A10 | 332/380 | 330/380 | −2 |
| A11 | 389/422 | 395/422 | +6 |
| A12 | 426/450 | 423/450 | −3 |
| A13 | 408/448 | 415/448 | +7 |
| A14 (unchanged generator) | 309/340 | 309/340 | 0 |
| **Total** | **2,632/3,042** | **2,578/3,042** | **−54** |

V2 improves **A10–A13 combined** by **8 passes** (1,555 → 1,563), but the **three ADLs lose 62 passes** (768 → 706). Overall detector eligibility drops from **2,501** to **2,447**, with the same 131 A14 complete-pass yaw holds. The larger losses occur in sit/stand folds 3–4 and TUG/walking. V2's improvement in some held-out forecasting metrics concerns a different outcome; this GATE does **not** establish an overall V2 synthetic-quality advantage over V1.

## Interpretation and next checks

The `train_only_complete_pass_v1` protocol calibrates boundary limits to train-only real transition 99th percentiles and shape/kinematic limits to 95th percentiles of sampled different-subject real pairs, separately by activity and fold. The earlier historical numerical GATE specification was unavailable when this protocol was developed: matching V1/V2 calibrations give a like-for-like comparison **within this protocol**, not equivalence to every earlier study.

Review representative real/generated trajectories in the low-yield cells and inspect A14 yaw holds before deciding on synthetic detector inputs. This ZIP contains **no detector placement manifests** (`detector_uniform`, `detector_fall`, `detector_adl`), so it cannot establish feasible placement ratios, verify detector trial arrays, or report detector performance. For an independent signal-level audit, retain both generator packages and the mixed V2 `prepared/` real arrays. Keep validation and test subjects real-only and partitioned from generator training subjects.
