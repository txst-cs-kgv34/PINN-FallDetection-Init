# Mixed ADL and fall DeepONet V2: calibrated physics retrain

This completed experiment compares a seven-activity planar DeepONet with and without the **same inherited CartPole residual equations**. It includes A10–A13 falls, younger walking, older TUG, and sit/stand. A14 rotation and yaw remain in the separate A14 experiment. The output is θ and CoM-x, not a 32-joint skeleton. Its source data match the corrected mixed V1 run; the V2 checkpoints were trained afresh.

## Completed run and main result

The supplied results archive contains 410 real prepared trials, 100 complete training arms (five folds × five seeds × four weights), 50 matched held-out evaluations, and 2,702 candidate trajectories from the two validation-selected nonzero-physics seeds per fold. All candidates are **ungated**. See `FINDINGS.md` for activity, fold, and V1 comparisons.

For A10–A13 held-out falls, averaged equally across activities and all 25 fold/seed pairs, the calibrated V2 physics model has θ RMSE **22.33°** versus **22.13°** without physics, and CoM-x RMSE **31.69 cm** versus **31.20 cm** without physics. Physics still trails slightly on aggregate falls, but its fall error gap is much smaller than in mixed V1 (θ: 22.75° versus 22.19°; x: 32.37 cm versus 30.60 cm). Across all seven activities, V2 improves normalized held-out forecast MSE from **1.877** (data-only) to **1.821** (physics), a 2.96% reduction; this does not establish a fall-specific physics win.

## What changed from the corrected mixed experiment

- Both residual channels use V2's physical scales: angular residual divided by `gravity / stick_length`, horizontal residual divided by `gravity`. Smooth L1 losses are computed per activity present in the batch and then averaged. The residual equations in `operator_core_mixed.py` are unchanged.
- Physics weight increases linearly over 100 epochs; maximum epochs 800, minimum epochs 100, and patience 100 apply to **all weights including zero**. The weight grid, five seeds, sampling, optimizer, seven-condition architecture, 15 s horizon, 1 m x normalization, 0.40 s observed-only context, and subject folds are retained from the corrected mixed run.
- Histories log separate forecast and physics losses, physics loss by activity, fall/ADL validation scores, and a weighted physics/data gradient-norm ratio on the first batch every ten epochs. The subject-activity-balanced **seven-activity validation MSE** remains the checkpoint and weight-selection criterion for a comparable test. Selection records both the best *nonzero* physics weight and the overall winner, which can be zero.
- The two lowest validation-ranked **nonzero physics** seeds per fold generate ungated candidates for the quality GATE. This selection does not itself establish a physics advantage. A zero-weight arm winning overall remains visible in `selected_physics.json`.

## Inputs and preparation

Place this folder beside `Fifteen_Subject_DeepONet_A10_A13_Activity_Specific_Physics_V2_5_Seeds` and `ADLSamples` inside `PINN-FallDetection-Init`. The sibling V2 A10–A13 folder must contain `experiment.json`, `prepare_data.py`, `audit_adapter/`, and its prepared `outputs/real_data_full/planar/` data and manifest. The repo root must contain `human_subjects_demographics.csv`. `python prepare.py --adl-zip path/to/ADLSamples.zip` is an alternative to a directory.

`python prepare.py` expects 410 usable trials: walking 64, sit/stand 66, older TUG 23, A10 58, A11 64, A12 68, A13 67. It retains the six preidentified excluded ADL trials. This step makes fresh prepared arrays under this V2 folder; do not reuse previously generated or gated candidates as training data. Both the mixed V1 and this V2 should use the same real source files for a meaningful comparison.

## Sun server: up to eight GPUs

The launcher activates `$HOME/.venv/bin/activate`, sets `CUBLAS_WORKSPACE_CONFIG=:4096:8`, and uses all GPUs reported by `nvidia-smi` by default. Each GPU runs one independent fold/seed job at a time. Four physics weights run sequentially within that job from matched initial states, and the next fold/seed begins when it completes. No model is split across GPUs. Keep other GPU jobs in mind if they share the server; set `SUN_GPU_IDS=0,1,2,3` to restrict this launcher to those devices. Logs go to `logs/<stage>/`.

```bash
cd ~/PINN-FallDetection-Init/Mixed_ADL_Fall_DeepONet_V2
source "$HOME/.venv/bin/activate"
python prepare.py
python -m unittest test_context_boundary.py test_v2_calibration.py
bash run_sun.sh train
bash run_sun.sh evaluate
bash run_sun.sh generate
bash run_sun.sh package
```

On a shared server, choose the GPUs assigned to you before starting, for example `SUN_GPU_IDS=0,1,2,3,4 bash run_sun.sh train`. If the variable is unset, the launcher uses **all visible GPUs**, including GPUs busy with other users; it does not dynamically identify idle devices. Check `nvidia-smi` first.

`train` runs 25 fold/seed jobs with four weights each (100 arms); on an eight-GPU server, up to eight jobs run simultaneously. Training all five folds for one seed is `bash run_sun.sh train 1`. `evaluate` accepts seed indices; `generate` accepts **fold numbers** and requires complete selection across all five folds. Every stage is resumable and checks the checkpoint/training protocol or generated manifest. If any GPU job fails, the script exits with an error; inspect that job's log and rerun the same command. `package` requires all 100 training arms, all 50 held-out evaluations, and the 10 selected generation manifests, then produces `Mixed_ADL_Fall_DeepONet_V2_Results.zip` for review.

If GPU memory is constrained, select fewer devices, e.g. `SUN_GPU_IDS=0,2 bash run_sun.sh train`. The GPU IDs refer to physical indices reported by `nvidia-smi`; each subprocess sees one device as `cuda:0`. Prepared inputs and saved results are shared on disk, while each fold/seed has distinct output paths.

## Interpretation and limits

Use **only validation metrics** to select models. Report the matched zero-weight arm and fall/ADL held-out outcomes separately; selecting physics seeds for generation is not a test victory. The previous held-out subjects were already inspected before V2 was designed, so its comparison is exploratory for claims about generalization. Finite candidate files and training-only sources do not establish plausible synthetic motion. Apply the separate activity-by-fold complete-pass quality GATE: all four boundary checks, both normalized RMSE and normalized DTW, and at least five of six kinematic checks. A14 also requires yaw review. The fixed-pivot approximation during walking and TUG remains a modeling limitation.


| File | What it explains |
|---|---|
| `operator_core_mixed.py` | Main architecture: context encoder, controller inference, branch/trunk networks, forward prediction, and physics residual |
| `mixed_core.py` | Model construction, configuration loading, activity handling, and subject splits |
| `config.json` | Seven activity labels, training settings, physics weights, and generation settings |
| `loss_calibration.py` | V2 residual scaling and calibrated loss calculation |
| `train.py` | How the model and losses are used during training |

One practical detail: this V2 folder is not fully standalone. It reads experiment.json from the sibling Fifteen_Subject_DeepONet_A10_A13_Activity_Specific_Physics_V2_5_Seeds folder; preparation also imports its prepare_data.py and audit_adapter/.