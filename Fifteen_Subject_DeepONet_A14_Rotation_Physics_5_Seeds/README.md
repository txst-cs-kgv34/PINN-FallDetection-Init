# A14 rotation physics DeepONet: isolated checkpoints and generation

This folder extracts **only the A14 rotation model path** from the supplied `Fifteen_Subject_DeepONet_A10_A13_Unified_A14_Rotation_Physics_5_Seeds.zip`. It contains the 49 prepared A14 trials and the original 25 full rotation checkpoints (five subject folds × five seeds), along with their validation histories, held-out evaluations, and plots. It contains **no A10–A13 prepared trials, planar checkpoints, or planar results**. Use the separate `Fifteen_Subject_DeepONet_A10_A13_Activity_Specific_Physics_V2_5_Seeds` experiment for A10–A13.

`operator_core.py` was copied **byte-for-byte** from the A14 source to preserve the trained network architecture and physics equations. Its unused planar branches remain in this common source file; the A14-only entry points run **rotation** only. In particular, `model.activity_count` remains **4** because changing its size would invalidate the trained A14 checkpoint, even though this folder loads only A14 examples. The original configuration is preserved in `source_experiment.json`; `experiment.json` changes only the experiment name, archive name, and removal of unused planar data-selection keys. `SOURCE_PROVENANCE.json` records the attached archive's SHA-256 digest.

## Previously trained A14 runs

Run `python validate_prepared_data.py` to check the 49 provided A14 arrays. Training code is retained as `train_fold.py` for provenance and independent A14 retraining, but **no retraining is needed to use the included checkpoints**. Running it again would replace the corresponding existing run. The original A14 fold validation subjects differ from the mixed ADL experiment's validation subjects, although the young held-out test subjects match.

This model predicts **θ, CoM-x, and unwrapped yaw**, from the first 0.40 seconds of a real A14 trial. It does not produce a 32-joint skeleton. Prepared A14 clips stop at apparent contact and use the original 100 Hz grid and rotation residual. The original results are included unmodified, even when their embedded display name mentions the older combined A10–A13/A14 experiment; that name records training provenance and does not endorse its planar arm.

## Validation-only physics seed selection

`python select.py` reads only `training_selection.json` and `fold_manifest.json`, verifies each checkpoint exists, and ranks the five **physics-trained A14 seeds within each fold** by the lowest validation forecast MSE. It never uses held-out test metrics or a data-only arm. The existing selected set is recorded in `results/rotation/full/selected_physics_seeds.json`:

| Fold | Selected A14 seed indices | Validation scores (lower is better) |
| ---: | --- | --- |
| 1 | 4, 1 | 3.1194, 3.9869 |
| 2 | 3, 2 | 3.1286, 3.1336 |
| 3 | 5, 3 | 2.9180, 3.0549 |
| 4 | 2, 5 | 6.2588, 6.7340 |
| 5 | 1, 2 | 2.4572, 2.5837 |

These are **A14's own** selected seeds. They need not have the same indices as the mixed model's top two physics seeds (folds 1–5: `3/4`, `1/3`, `2/4`, `4/1`, `5/2`). Each model must select using its own validation scores.

## Generate and package

Place this folder beside `Mixed_ADL_Fall_DeepONet` inside `PINN-FallDetection-Init`. Use the same Python environment as the mixed experiment. On the Sun server:

```bash
bash run.sh select
bash run.sh generate --device cuda
bash run.sh package
```

You can generate a single fold with `bash run.sh generate --fold 1 --device cuda`. Generated files go to `generated/fold_NN/seed_NN/`; every candidate manifest is marked **ungated**. `bash run.sh package` produces `Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip` from A14 code, checkpoints, source arrays, metrics, and any generated files. The scripts use `$HOME/.venv/bin/activate` and `CUBLAS_WORKSPACE_CONFIG=:4096:8`. The standalone Python commands can also be run directly in an active environment.

For each fold, generation uses only A14 source subjects in the intersection of the A14 training partition and the mixed experiment's training partition. `MIXED_SPLITS.json` is a frozen, checked snapshot from `Mixed_ADL_Fall_DeepONet_Results.zip`: it verifies the matched outer test subjects and excludes mixed validation subjects as *generation sources*. The original A14 model itself, however, **was trained on two subjects that the mixed model uses for validation in each fold**. Therefore, source filtering alone does **not** establish independence for downstream detector validation. If the detector uses those mixed validation subjects, retrain the A14 generator with aligned partitions before claiming a leakage-free augmentation evaluation.

The generation path masks all future θ/x/yaw input after the observed boundary. The inherited training/evaluation code calculated a central-difference context derivative at the last observed frame; that derivative can see one frame beyond the 0.40-second boundary. This creates a small train/generate context mismatch and makes the inherited held-out forecast numbers unsuitable as a strictly past-only forecast claim without retraining. The unchanged checkpoint is retained so this limitation is visible and reproducible.

## Quality status

The A14 held-out yaw RMSE is substantial in several folds: among the validation-selected models, fold 2 reports about **163–173°** on the held-out A14 activity and fold 5 about **122–124°**. These are reasons for careful real-versus-generated yaw review, not proof of plausible rotation. The generated θ/x/yaw trajectories remain **candidate data only** until a dedicated A14 quality GATE checks continuity, yaw trajectory and direction, displacement, plausibility, diversity, and source partitioning. Passing a file-structure check or selecting a low validation score does not approve synthetic A14 motion.

The current package includes no synthetic candidate files until `generate` is run in a PyTorch environment. No source model weights were altered during extraction.
