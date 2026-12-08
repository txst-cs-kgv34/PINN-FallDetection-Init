# Mixed ADL and A14 complete-pass GATE: packaged result review

Reviewed `Mixed_ADL_A14_CompletePass_Gate_Results.zip` from the Sun run (SHA-256 `d3b48c50608b50ae30029d23833c9517d83c0c974beca6395a6253eb7415a4d0`). This document checks the **packaged reports and placement manifests**. The archive's `PACKAGE_MANIFEST.json` explicitly declares `quality_report_only=true` and `real_or_synthetic_trajectory_arrays_included=false`. It contains no real or synthetic trajectory `.npz` arrays or input generator archives. Signal values and the reported GATE metrics could therefore not be independently recalculated from this ZIP.

## Quality GATE

The report has 3,042 unique fold/activity/trial/seed candidate keys: 2,702 mixed planar and 340 separate A14 rotation candidates. There are 40 fold/activity calibration entries and 40 corresponding pass-summary rows. No candidate has a recorded processing error. Recomputing each Boolean decision from its recorded metric-check flags reproduces all 2,632 complete-pass results: all four boundary checks, both normalized shape checks, and at least five of six kinematic checks. The 131 additional A14 complete-pass candidates held for yaw review leave 2,501 detector-eligible candidates.

| Activity | Candidates | Complete pass | Detector eligible | Eligible fraction |
| :-- | --: | --: | --: | --: |
| Older TUG | 138 | 61 | 61 | 44.2% |
| Younger walking | 432 | 345 | 345 | 79.9% |
| Sit/stand | 432 | 362 | 362 | 83.8% |
| A10 | 380 | 332 | 332 | 87.4% |
| A11 | 422 | 389 | 389 | 92.2% |
| A12 | 450 | 426 | 426 | 94.7% |
| A13 | 448 | 408 | 408 | 91.1% |
| A14 | 340 | 309 | 178 | 52.4% |
| **Total** | **3,042** | **2,632** | **2,501** | **82.2%** |

The weakest complete-pass group is TUG: fold 2 passes 3/26 candidates, folds 3 and 4 each pass 11/32. Across all TUG candidates, 61 fail the kinematic block, 28 fail at least one shape check, and 6 fail at least one boundary check; these failure groups overlap. Sit/stand has 59 candidates failing a boundary check, particularly the θ velocity-gap check (48). These counts describe the current threshold protocol, not clinical realism.

For A14, the complete-pass/eligible counts by fold are 58/27, 55/32, 61/31, 70/53, and 65/35. The yaw review flags cover 78 candidate copies with a source one-frame yaw step greater than 30° and 88 with an opposite generated yaw direction; 18 have both flags. These holds are additional to the 4+2+6 decision. Previously observed large A14 yaw forecast errors still require trajectory review before accepting its candidates.

The thresholds in `calibration.json` use the documented `train_only_complete_pass_v1` protocol. The earlier detector preparation attachments did not supply the older GATE's numerical thresholds or metric definitions, so these results do not establish equivalence to that historical protocol. Neither the threshold calibration nor the signal metrics can be independently verified without the underlying real and generated arrays.

## Prepared detector manifests

The archive contains all three placement families and their five-fold manifests for every feasible ratio. The JSON and JSONL entries agree exactly. Each manifest lists the same 459 distinct real trials: 410 mixed activities and 49 A14 trials. Real counts by fold are shown below; the same real examples recur across different folds and should not be summed as independent samples.

| Fold | Real train (fall / ADL) | Real validation (fall / ADL) | Real test (fall / ADL) | Uniform synthetic at 0.15 (fall / ADL) |
| --: | :-- | :-- | :-- | :-- |
| 1 | 197 / 98 | 45 / 25 | 64 / 30 | 30 / 15 |
| 2 | 209 / 95 | 39 / 23 | 58 / 35 | 31 / 14 |
| 3 | 211 / 99 | 36 / 22 | 59 / 32 | 33 / 14 |
| 4 | 206 / 108 | 43 / 24 | 57 / 21 | 31 / 16 |
| 5 | 197 / 101 | 41 / 17 | 68 / 35 | 29 / 15 |

| Placement | Feasible synthetic:real ratios across all folds | Synthetic entries across five manifests at largest feasible ratio |
| :-- | :-- | --: |
| Uniform, all eight activities | 0, 0.05, 0.10, 0.15 | 228 (154 fall, 74 ADL) at 0.15 |
| Fall-only, A10–A14 | 0, 0.05, 0.10, 0.15, 0.25 | 257 fall at 0.25 |
| ADL-only, walking/TUG/sit-stand | 0, 0.05, 0.10, 0.15 | 74 ADL at 0.15 |

All 5 × 459 real entries per placement/ratio have distinct IDs within their fold. Within each fold, train, validation, and test subject sets are disjoint. Every synthetic entry is in train, is tied to a training subject, has an eligible fold/activity/trial/seed GATE row, and uses at most one generator variant per source trial. The per-activity synthetic counts match the requested ratio with nearest-integer rounding. All sample labels, physical mass/height metadata, declared 30 Hz sampling, positive durations, and channel lists passed manifest-level checks. A14 records advertise optional yaw; θ and CoM-x are common to all eight activities. These are metadata checks only, since the arrays are absent.

Uniform and ADL-only 0.25 are skipped because fold 2 TUG has two eligible distinct source trials for a target of three. Fall-only 0.5 is skipped because fold 5 A14 has 18 eligible distinct source trials for a target of 19. The `ratio_availability.csv` files record shortages for the other skipped ratios. The zero-ratio manifests provide a real-only detector baseline.

## Status and next check

Every selected synthetic row has `quality_gate_pass=true`, `quality_approved=false`, and `review_status=pending_metric_protocol_review`. Thus the manifests can support controlled detector preparation, but the candidates are **not approved synthetic training data yet**. Confirm the intended GATE metric/threshold protocol, inspect flagged yaw and representative real/generated trajectories, and verify the server's referenced `detector_*/trials/*.npz` arrays before training or claiming motion quality. For an independent audit here, provide those trial arrays and the two generator result archives plus the matching mixed `prepared/` directory. Fold-level subject separation and manifest counts are verified in this packaged review; detector performance has not been measured.
