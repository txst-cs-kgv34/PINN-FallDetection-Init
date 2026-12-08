# Mixed ADL/fall + A14 rotation: complete-pass quality GATE and detector preparation

Place this folder beside `Mixed_ADL_Fall_DeepONet` and `Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds` inside `PINN-FallDetection-Init`. It audits the **top two validation-selected physics seeds per fold** from the corrected mixed model and the corrected separate A14 model. It prepares subject-disjoint, 30 Hz θ/CoM-x data for the proposed `CoM_Transformer_Physics_Augmentation` detector. A14 also retains unwrapped yaw as an *optional* channel; do not silently interpret zero yaw for planar activities. These signals are not 32-joint skeletons.

The scripts you attached for the earlier detector preparation use 30 Hz `theta_rad`, `x_m`, binary label (ADL 0/fall 1), subject grouping, and physical `mass_kg`/`height_m`. This package uses that schema. It does **not** implement the Transformer or train a detector.

## Inputs and commands on Sun

Use the corrected results generated on Sun and the `prepared/` directory from that **same** mixed training run. You need Python with NumPy. The scripts check checkpoint SHA-256, source subjects, activity labels, subject splits, the 100 Hz grid, and exact preservation of observed frames 0–40. They compare the 410 mixed trial IDs, source hashes and valid lengths to the trained manifest; absolute source paths may differ after moving computers. The A14 ZIP contains its own 49 real prepared arrays. The bundled A14 frozen mixed split SHA-256 must match the actual mixed results manifest.

```bash
cd PINN-FallDetection-Init/Mixed_ADL_A14_CompletePass_Gate
source "$HOME/.venv/bin/activate"
python -m unittest test_gate.py
bash run.sh gate
bash run.sh prepare
bash run.sh prepare_fall
bash run.sh prepare_adl
bash run.sh package
```

`run.sh` activates `$HOME/.venv/bin/activate`. Default input names are the archives produced by each experiment's `package` stage. If you have different filenames, set `MIXED_RESULTS`, `A14_RESULTS`, and `MIXED_PREPARED` to the corresponding paths before running. The package command makes a small review ZIP with gate records and ratio manifests; it omits trajectory arrays, which remain on your server.

The direct CLI allows custom input and output paths:

```bash
python gate.py --mixed-results ../Mixed_ADL_Fall_DeepONet/Mixed_ADL_Fall_DeepONet_Results.zip \
  --a14-results ../Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds/Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip \
  --mixed-prepared ../Mixed_ADL_Fall_DeepONet/prepared --output gate_results
python prepare_detector.py --gate gate_results \
  --mixed-results ../Mixed_ADL_Fall_DeepONet/Mixed_ADL_Fall_DeepONet_Results.zip \
  --a14-results ../Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds/Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip \
  --mixed-prepared ../Mixed_ADL_Fall_DeepONet/prepared \
  --placement uniform --ratios 0,0.05,0.1,0.15,0.25,0.5,1 --output detector_uniform
```

Use a new output directory for every preparation run. `prepare_detector.py` checks the real array hashes captured at GATE time, so data cannot change between stages unnoticed.

## Metric definitions and calibration

**The three attached prior detector-preparation scripts did not contain the old GATE's metric functions or numerical thresholds.** This is a documented, train-only calibrated `train_only_complete_pass_v1` implementation of the requested complete-pass structure. Confirm its definitions and limits against your earlier GATE before claiming historical protocol equivalence. No validation/test subjects or synthetic samples fit the limits.

For **each activity in each fold**, the script builds empirical limits from *real training trials only*. It compares at most 200 deterministic pairs from different real training subjects for shape/kinematics; it uses the 95th percentile of those real-pair errors. It sets each boundary limit to the 99th percentile of real training transitions at 0.40 s. It fails if an activity/fold has fewer than two real training subjects. There is no pooled fall-vs-ADL threshold and no test-driven tuning.

| Required block | Checks | Definition |
| :-- | :-- | :-- |
| Boundary, all 4 | θ position step, x position step, θ velocity gap, x velocity gap | Absolute frame-40→41 step; slope gap between 11 real observed points and the next 11 generated points at 100 Hz. |
| Shape, both 2 | Normalized RMSE, normalized DTW | Anchor each trajectory at frame 40 and interpolate the future to 64 equally spaced phase points. Scale each channel by its fold/activity real-training 95th–5th percentile range (floors 0.05 rad θ, 0.05 m x, 0.10 rad yaw). Average across normalized channels. DTW uses mean Euclidean channel cost over a 64×64 dynamic program. A14 includes yaw in both. |
| Kinematic, ≥5 of 6 | Planar: θ/x velocity, acceleration, jerk RMSE. A14: θ/x/yaw velocity and acceleration RMSE. | Differentiate the normalized, phase-resampled trajectory with respect to its actual future duration; compare to the conditioned real source on the same 64 phase points. Calibrate each check against different-subject real trial pairs. |

`complete_pass` means **all four boundary limits**, **both shape limits**, and **at least five of six kinematic limits** passed. File validity, source-partition identity and exact observed-prefix agreement are mandatory prerequisites; malformed input fails rather than producing a passing row. `candidate_gate.jsonl` records every metric and per-metric Boolean, while `calibration.json` records the fitted limits, channel scales, real-array digests and input archive digests. `pass_summary.csv` reports every fold/activity separately.

For A14, `source_yaw_step_flag` marks a real source with a >30° one-frame yaw step; `yaw_direction_review_flag` marks a generated continuation with the opposite net yaw direction when its source turns by at least 30°. These are **review holds outside the 4+2+6 rule**. `detector_eligible` requires `complete_pass` and neither hold. The 30° review threshold is an explicit working assumption, not an earlier GATE threshold. Preserve these flags and inspect original source tracking before deciding whether to override them.

## Detector placement manifests

`prepare_detector.py` materializes 459 distinct real trials and the selected GATE-eligible synthetic variants at **30 Hz**. Each `trials/*.npz` has `time_s`, `theta_rad`, `x_m`, `valid_mask`, binary `label`, `activity_id`, rate, physical mass and height; A14 files also have `yaw_rad`. A resampling step uses interpolation from 100 Hz; A14 yaw stays unwrapped. JSON/JSONL fold manifests include source subject/trial, activity, fold/seed, path, and split. Every validation and test example is **real**. Synthetic variants remain with their real source in the training subjects; no windows are made before splitting.

`--placement uniform` applies the same synthetic:real ratio separately to all eight activities; `fall_only` applies it to A10–A14; `adl_only` applies it to walking, TUG, and sit/stand. Ratios are calculated against the **real training count per activity/fold**, rounded to the nearest integer. At most one generator variant is chosen per distinct real source trial, using a deterministic hash order. If *any* activity/fold lacks enough eligible source trials, that ratio's five-fold manifests are skipped and `ratio_availability.csv` gives the shortage. The zero-ratio baseline is always available. Output directories are `detector_uniform`, `detector_fall_only`, and `detector_adl_only`; use their `ratio_*` fold manifests for separate controlled detector runs.

The manifests mark selected synthetic files `quality_gate_pass=true`, `quality_approved=false`, and `review_status=pending_metric_protocol_review` until you accept these metric definitions or supply the earlier GATE. This prevents the provisional calibration from being reported as a previously approved synthetic set. `PILOT_FINDINGS.md` records the earlier local dry run; `FINDINGS.md` reviews the packaged Sun result reports and placement manifests.

## Review of the packaged Sun results

`Mixed_ADL_A14_CompletePass_Gate_Results.zip` contains the 3,042 candidate GATE rows, fold/activity calibration, pass summary, and three sets of detector placement manifests. The reviewed report records 2,632 complete-pass candidates and 2,501 detector-eligible candidates after A14 yaw review holds. The recorded uniform ratios feasible for all five folds are 0, 0.05, 0.10, and 0.15; fall-only also supports 0.25. For counts, fold-level details, and checks performed, see `FINDINGS.md`.

**The result ZIP intentionally omits all `trials/*.npz` files.** Its manifest paths refer to files under each `detector_*` output directory on Sun, not to members of the ZIP. Keep those directories alongside the results when running a detector. The archive also omits the input generator archives and the mixed `prepared/` directory. Therefore, this review verifies recorded values, metadata and split assignments but cannot reopen signal arrays, inspect waveforms, or independently recompute the GATE. To permit an independent signal-level audit, share the input generator archives and prepared arrays, or the `trials/` directories with their corresponding manifests. No synthetic set is marked approved by this review.

## Recommended detector comparison

Start with a shared θ/x, 30 Hz real-only baseline (`ratio_0`), then compare **fall-only**, **ADL-only**, and **uniform** feasible ratios under the same outer folds, detector seeds, window protocol, and real-only validation/test subjects. Fit feature normalization on real training subjects only and reuse it across placement conditions. Evaluate on real held-out subjects by activity as well as binary fall/non-fall performance; report AUPRC, sensitivity at a prespecified false-alarm rate, and false alarms per minute using the same window/hop duration. Keep the A14 yaw channel optional until you have a detector architecture that handles a missing yaw channel for planar activities. This package prepares the input manifests; it does not claim a detector improvement.
