# Mixed ADL/A10–A13 V2 + separate A14: complete-pass quality GATE

This folder checks the **2,702 new mixed V2 θ/x candidates** from `Mixed_ADL_Fall_DeepONet_V2` and the **340 previously generated A14 θ/x/yaw candidates** from the separate aligned A14 rotation model. It reuses the existing `train_only_complete_pass_v1` *metric and threshold definitions* exactly. The V2 name identifies the **mixed generator source**; it does not mean the GATE equations or limits were changed. A14 is not retrained here. These are CoM/operator trajectories, not 32-joint skeletons.

## Required inputs

Place this folder alongside both generator folders inside `PINN-FallDetection-Init`:

- `../Mixed_ADL_Fall_DeepONet_V2/Mixed_ADL_Fall_DeepONet_V2_Results.zip`: complete 100-arm mixed V2 results, with top-two physics generation.
- `../Mixed_ADL_Fall_DeepONet_V2/prepared/`: **all 410 real source `.npz` arrays plus `manifest.json` from that same V2 preparation**. The results ZIP intentionally omits these arrays.
- `../Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds/Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip`: corrected, aligned separate A14 package containing 49 real A14 arrays and the two selected A14 physics seeds per fold. The A14 `MIXED_SPLITS.json` must match the mixed V2 source manifest and the actual fold subject partitions.

Use `MIXED_RESULTS`, `MIXED_PREPARED`, or `A14_RESULTS` environment variables to override a default path. For example, `MIXED_RESULTS=/path/to/Mixed_ADL_Fall_DeepONet_V2_Results.zip bash run.sh gate`.

## Run

```bash
cd ~/PINN-FallDetection-Init/Mixed_ADL_A14_CompletePass_Gate_V2
source "$HOME/.venv/bin/activate"
python -m unittest test_gate.py
bash run.sh gate
bash run.sh package
```

`gate` needs NumPy but no GPU. Its outputs are `gate_results/calibration.json`, `candidate_gate.jsonl`, and `pass_summary.csv`. The package stage makes `Mixed_ADL_A14_CompletePass_Gate_V2_Results.zip` with the reports and code; it omits original and synthetic trajectory arrays. The reviewed Sun run has **3,042 candidate rows** (2,702 mixed V2 and 340 A14) and **40 activity/fold calibration rows**; the script stops rather than silently dropping candidates.

## Reviewed Sun result

The supplied V2 package reports **2,578/3,042 complete passes (84.7%)**. A further **131 A14 complete-pass candidates** have yaw review holds, leaving **2,447/3,042 detector-eligible flags (80.4%)**. These are candidate copies across folds and selected seeds, not distinct motion trials. TUG passes 49/138 (35.5%); A10–A13 together pass 1,563/1,700 (91.9%). See `FINDINGS.md` for all eight activity totals, each fold, failure patterns, and the comparison with V1. A `detector_eligible` flag is a screening result; the package does not approve motion for detector training by itself.

Optional detector preparation reuses the existing fold-safe data schema and placement modes:

```bash
bash run.sh prepare        # uniform placement across all eight activities
bash run.sh prepare_fall   # A10–A14 only
bash run.sh prepare_adl    # walking, TUG, sit/stand only
bash run.sh package        # include their manifests, not their trial arrays
```

The prepared detector folders contain 30 Hz trial arrays on your server and JSON/JSONL fold manifests. The packager omits `trials/*.npz`; keep them with the manifests when running the detector. Each `prepare*` stage checks the exact SHA-256 digests of both generator archives and every mixed real `.npz` recorded at GATE time. Use a fresh output directory if you rerun preparation after changing inputs. The supplied default ratio grid is inherited from the previous gate; a ratio is skipped when **any** activity/fold lacks enough eligible distinct source trials. Inspect `ratio_availability.csv` rather than assuming that a requested placement ratio was prepared.

## Complete-pass rule, independently per fold and activity

The limits use **real training subjects only**: boundary thresholds are the 99th percentile of real transitions, and shape/kinematic thresholds are the 95th percentile of up to 200 seeded, different-subject real pairs. Phase-normalized future trajectories have 64 points. A subject/activity with fewer than two training subjects fails calibration. No synthetic, validation, or test samples set thresholds.

| Block | Checks | Requirement |
| --- | --- | --- |
| Boundary continuity | θ and x frame-40→41 position steps; θ and x left/right velocity gaps | **All four** must pass |
| Shape | Normalized RMSE and normalized DTW after channel scaling and phase resampling | **Both** must pass |
| Kinematics | Planar: θ/x velocity, acceleration, jerk RMSE; A14: θ/x/yaw velocity and acceleration RMSE | **At least five of six** must pass |

The previous GATE's scales, percentile floors, sampling seed, interpolation, DTW, and thresholds are unchanged. A14 yaw enters shape and kinematic checks; its four boundary checks remain θ/x. The input must also be finite, have the expected 100 Hz grid, maintain the real observed prefix exactly through frame 40, match the source duration, use the selected checkpoint, and originate from the proper training partition. V1 mixed results are **rejected even though their prepared manifest is identical to V2's**, because the gate requires `scaled_activity_balanced_ramp100_v2` in the mixed selection, checkpoint, and candidate manifests.

For A14, `source_yaw_step_flag` (>30° one-frame source yaw jump) and `yaw_direction_review_flag` (opposite net yaw direction when the source turns at least 30°) remain separate review holds. `complete_pass` is the 4+2+5-of-6 rule; `detector_eligible` additionally requires neither yaw hold. This distinction and the per-check Booleans are saved in every candidate row.

The train-only calibrated thresholds were developed in the previous gate project because an older numerical GATE specification was not supplied. The reviewed V2 report contains the **same 40 calibration entries and the same 410 real-array SHA-256 hashes** as the earlier V1 GATE report. This permits a like-for-like **protocol** comparison; it does not establish equivalence to some other historical GATE specification. Passing the GATE is a screening result, not proof of clinical motion realism or a fall-detector improvement. The supplied result ZIP contains no trajectory arrays or detector placement manifests; keep the original generator packages and server `prepared/` arrays for an independent signal-level audit and for detector preparation.
