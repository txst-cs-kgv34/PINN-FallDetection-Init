# A14 rotation physics DeepONet: isolated checkpoints and generation

This folder extracts **only the A14 rotation model path** from the supplied `Fifteen_Subject_DeepONet_A10_A13_Unified_A14_Rotation_Physics_5_Seeds.zip`. It contains the 49 prepared A14 trials and the original 25 full rotation checkpoints (five subject folds × five seeds), along with their validation histories, held-out evaluations, and plots. It contains **no A10–A13 prepared trials, planar checkpoints, or planar results**. Use the separate `Fifteen_Subject_DeepONet_A10_A13_Activity_Specific_Physics_V2_5_Seeds` experiment for A10–A13.

`operator_core.py` was copied **byte-for-byte** from the A14 source to preserve the trained network architecture and physics equations. Its unused planar branches remain in this common source file; the A14-only entry points run **rotation** only. In particular, `model.activity_count` remains **4** because changing its size would invalidate the trained A14 checkpoint, even though this folder loads only A14 examples. The original configuration is preserved in `source_experiment.json`; `experiment.json` changes only the experiment name, archive name, and removal of unused planar data-selection keys. `SOURCE_PROVENANCE.json` records the attached archive's SHA-256 digest.

## Previously trained A14 runs

Run `python validate_prepared_data.py` to check the 49 provided A14 arrays. Training code is retained as `train_fold.py` for provenance and independent A14 retraining, but **no retraining is needed to use the included checkpoints**. Running it again would replace the corresponding existing run. The original A14 fold validation subjects differ from the mixed ADL experiment's validation subjects, although the young held-out test subjects match. The complete rerun commands are below.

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

## Use the included checkpoints now

Place this folder beside `Mixed_ADL_Fall_DeepONet` inside `PINN-FallDetection-Init`. From inside this A14 folder on the Sun server, run:

```bash
source "$HOME/.venv/bin/activate"
python validate_prepared_data.py
bash run.sh select
bash run.sh generate --device cuda
bash run.sh package
```

`run.sh` activates `$HOME/.venv/bin/activate` and sets `CUBLAS_WORKSPACE_CONFIG=:4096:8`, so manually sourcing the environment is necessary only for the direct `python validate_prepared_data.py` command. You can generate a single fold with `bash run.sh generate --fold 1 --device cuda`. Generation uses the ten A14 checkpoints chosen by `select.py`; it does not use the mixed model's checkpoint or any A14 data-only model. Generated files go to `generated/fold_NN/seed_NN/`; every candidate manifest is marked **ungated**. `bash run.sh package` produces `Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip` from A14 code, checkpoints, source arrays, metrics, and any generated files.

## Reproduce the A14 training in the future

Use a **fresh copy** of this folder next to the same source data and audit folders within `PINN-FallDetection-Init`. Training in the supplied folder overwrites its original A14 checkpoint and result files. The raw `data/processed/Fifteen_Subject_Real_Fall_Physics_Ready` trial manifest and each `S*_PINN_audit` folder must be available at the paths in `experiment.json`; they are not part of this package. Verify those inputs before regenerating the included prepared arrays:

```bash
cd Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds
source "$HOME/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8
python validate_setup.py
python prepare_data.py --mode full --overwrite
python validate_prepared_data.py --mode full
```

The `--overwrite` flag is for the **fresh copy**: the ZIP already contains the original 49 prepared arrays. Once the regenerated preparation passes validation, train **only** the rotation model for all five folds and five prescribed seed indices:

```bash
for seed in 1 2 3 4 5; do
  for fold in 1 2 3 4 5; do
    python train_fold.py --model-group rotation --mode full \
      --fold "$fold" --seed-index "$seed" --device cuda
  done
done
python aggregate_results.py --model-group rotation --mode full
python select.py
python generate.py --device cuda
python package_results.py
```

Always pass `--mode full`; the training script defaults to a short **smoke** run. `train_fold.py` also evaluates each newly trained checkpoint on its held-out fold, so there is no separate evaluation command in this inherited A14 pipeline. `aggregate_results.py` summarizes those saved evaluations; `select.py` picks two seeds per fold using validation scores only. Check `MIXED_SPLITS.json` against the mixed experiment before combining candidates if its subject partitions or source manifest have changed. These commands **reproduce the inherited A14 protocol**, including its context-derivative and validation-partition limitations described below. A corrected past-only, aligned-partition experiment requires updating the training and evaluation code consistently and retraining; rerunning the commands above alone does not correct those limitations.

For each fold, generation uses only A14 source subjects in the intersection of the A14 training partition and the mixed experiment's training partition. `MIXED_SPLITS.json` is a frozen, checked snapshot from `Mixed_ADL_Fall_DeepONet_Results.zip`: it verifies the matched outer test subjects and excludes mixed validation subjects as *generation sources*. The original A14 model itself, however, **was trained on two subjects that the mixed model uses for validation in each fold**. Therefore, source filtering alone does **not** establish independence for downstream detector validation. If the detector uses those mixed validation subjects, retrain the A14 generator with aligned partitions before claiming a leakage-free augmentation evaluation.

The generation path masks all future θ/x/yaw input after the observed boundary. The inherited training/evaluation code calculated a central-difference context derivative at the last observed frame; that derivative can see one frame beyond the 0.40-second boundary. This creates a small train/generate context mismatch and makes the inherited held-out forecast numbers unsuitable as a strictly past-only forecast claim without retraining. The unchanged checkpoint is retained so this limitation is visible and reproducible.

## Quality status

The A14 held-out yaw RMSE is substantial in several folds: among the validation-selected models, fold 2 reports about **163–173°** on the held-out A14 activity and fold 5 about **122–124°**. These are reasons for careful real-versus-generated yaw review, not proof of plausible rotation. The generated θ/x/yaw trajectories remain **candidate data only** until a dedicated A14 quality GATE checks continuity, yaw trajectory and direction, displacement, plausibility, diversity, and source partitioning. Passing a file-structure check or selecting a low validation score does not approve synthetic A14 motion.

The current package includes no synthetic candidate files until `generate` is run in a PyTorch environment. No source model weights were altered during extraction.
