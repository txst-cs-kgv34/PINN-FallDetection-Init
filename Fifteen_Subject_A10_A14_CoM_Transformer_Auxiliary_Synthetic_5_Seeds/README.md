# A10–A14 CoM Transformer: auxiliary synthetic-loss experiment

**Completed pilot:** 30/30 runs. Both α=0.10 and α=0.25 reduced validation balanced accuracy relative to α=0 at fixed real exposure. Read `FINDINGS.md` for results, verification, and the next step.

This is a new, separate experiment folder. It reuses the prepared real and GATE-approved synthetic trajectories and changes detector training only. No DeepONet retraining or synthetic generation is performed by this package.

## Important correction: scope of the existing synthetic data

The current detector folds differ from the generator folds. The old detector split function excluded held-out **source subjects**, but did not check whether the generator that produced a training sample had trained on, or been selected using, detector-held-out subjects. These are different checks.

For example, detector fold 1 tests S44/S56/S49, while planar generator fold 1 trained on S56/S49 and used S44 for validation. Reusing that generator's synthetic samples can carry held-out information into detector training even if those samples' source subjects are in the detector training set.

Consequently, this package runs a **development optimization diagnostic**, not a clean held-out generalization experiment. Its purpose is to check how changing real exposure and synthetic loss weight affects training. Validation scores from this reuse protocol are also subject to upstream generator overlap; they cannot independently validate the best alpha. No test evaluation is performed automatically. The previous result audit verified predictions and recorded detector splits; it did not certify generator-level isolation.

`generator_folds.json` records the supplied A10–A13 V2 and A14 fold definitions. `validate` reports overlap; each run stores the affected samples. `--strict-provenance` rejects this data if overlap exists. A confirmatory study requires generators trained/selected within aligned detector training partitions and a corresponding audit of quality-gate calibration. Reuse of the current data is appropriate only with the diagnostic interpretation above.

## Architecture: unchanged

`model.py` is copied byte-for-byte from the completed ratio experiment:

- Inputs: 64 time steps × 2 features (theta, x), at 30 Hz.
- Conv1d projection (kernel 5), BatchNorm, GELU, dropout.
- Width 32, learned positional embedding.
- Two Transformer encoder layers, four attention heads, feedforward width 128.
- Masked temporal mean pooling and one binary logit.
- Dropout 0.2; AdamW with learning rate 0.0005, weight decay 0.0001, gradient clipping 1.

No yaw, new feature channel, physics residual, or additional learned branch is added to the detector. Physics remains upstream in the existing generator.

## What changes in training

| Item | Completed ratio experiment | New diagnostic |
|:--|:--|:--|
| Real ADL per update | 30 | 30 |
| Real falls per update | 30 / 18 / 12 | Always 30 |
| Synthetic falls per update | 0 / 12 / 18, replacing real falls | 0 / 30 / 30, separate auxiliary pass |
| Loss | Mean BCE over mixed batch | Class-balanced, source-weighted BCE |
| Training duration | Early stopping | All 60 epochs × 32 updates = 1,920 updates |
| Learning rate | Validation-driven ReduceLROnPlateau | Constant 0.0005 for all arms |
| Main checkpoint | Best validation loss | Final fixed-budget checkpoint |
| Secondary checkpoint | — | Best validation loss, explicitly secondary |
| Evaluation | Validation and test | Validation only, diagnostic |

Every condition sees the same ordered real windows (30 ADL and 30 real falls/update), with the same initialization and per-update real dropout seed. Synthetic draws use a separate NumPy RNG. Each activity supplies six real fall windows and six synthetic windows per update. Synthetic sampling chooses a source-trial family before a generated variant. Equal exposure means equal draws, including repeated samples, not equal unique dataset size.

Each full run sees 57,600 real ADL draws and 57,600 real fall draws. Positive-alpha arms additionally see 57,600 synthetic draws. Additional compute is logged through elapsed time and draw counts; it is not compute-matched to alpha=0. Baseline real *exposure* is held constant; its relative fall-loss weight necessarily decreases as alpha increases.

BatchNorm learns running statistics from the real batch only. The synthetic pass uses those running statistics in eval mode for BatchNorm, while affine parameters still receive gradients and other layers retain training mode. This avoids changing BatchNorm statistics using a fall-only auxiliary batch. Architecture is unchanged, but this synthetic-pass normalization policy is an explicit training change.

## Detector loss

For label y ∈ {0,1}, logit z and p = sigmoid(z), binary cross-entropy is

`BCE(z,y) = -[y log(p) + (1-y) log(1-p)]`.

The implementation uses `binary_cross_entropy_with_logits` for numerical stability. ADL labels are 0; real and synthetic fall labels are 1.

Define the means **separately**:

- `L_ADL`: BCE over 30 real ADL windows.
- `L_real`: BCE over 30 real fall windows.
- `L_syn`: BCE over 30 synthetic fall windows (positive-alpha arms only).

The new objective is:

`L = 0.5 L_ADL + 0.5 (L_real + alpha L_syn) / (1 + alpha)`.

| Arm | Alpha | ADL coefficient | Real-fall coefficient | Synthetic-fall coefficient |
|:--|--:|--:|--:|--:|
| alpha_000 | 0 | 0.5 | 0.5 | 0 |
| alpha_010 | 0.10 | 0.5 | 0.454545 | 0.045455 |
| alpha_025 | 0.25 | 0.5 | 0.4 | 0.1 |

Thus alpha=0.25 gives synthetic data 20% of **fall-loss weight**, and 10% of total loss weight. It is not 25% of the training batch. Alpha=0.10 gives 9.09% of fall-loss weight and 4.55% of total loss weight.

The old mean BCE was equivalent to `0.5 L_ADL + 0.3 L_real + 0.2 L_syn` for the 60:40 arm, or `0.5 L_ADL + 0.2 L_real + 0.3 L_syn` for 40:60. At alpha=0, the new objective is exactly the original real-only mean BCE for a balanced 60-window batch; this is tested at both the loss and gradient levels. The new baseline must still be rerun because the schedule/sampling protocol changed.

Validation BCE is unchanged and computed on real validation windows. Thresholds are selected from real validation trial probabilities, using the original balanced-accuracy criterion. Per-trial probabilities remain the maximum window probability. The data representation/contact-aligned fall-window limitations of the old experiment remain unchanged.

## Placement

Unzip at the repository root, alongside:

- `Fifteen_Subject_A10_A14_Fall_Detector_Data_Preparation/outputs/dataset_manifest.csv`
- `Fifteen_Subject_A10_A14_Fall_Detector_Data_Preparation/outputs/trials/`
- `Fifteen_Subject_A10_A14_CoM_Transformer_Auxiliary_Synthetic_5_Seeds/`

The existing data-preparation directory is reused. Raw data, checkpoints, and synthetic arrays are not duplicated into this code ZIP.

## Mac run

```bash
cd Fifteen_Subject_A10_A14_CoM_Transformer_Auxiliary_Synthetic_5_Seeds
chmod +x run.sh run_on_mac.sh
./run_on_mac.sh test
./run_on_mac.sh validate
./run_on_mac.sh smoke --device mps
./run_on_mac.sh pilot --device mps
./run_on_mac.sh compare
./run_on_mac.sh package-results
```

The launcher uses an activated virtual environment, otherwise `~/.venv`. Run `./run.sh setup` only if dependencies are missing. Alternatively set `FALL_DETECTOR_PYTHON` to the full path of your Python executable, or `FALL_DETECTOR_VENV` to an environment directory.

Pilot: 3 weights × 5 folds × 2 seeds (11,22) = **30 runs**. Each run has all 60 epochs; the pilot reduces the number of seeds, not exposure per run.

A full five-seed diagnostic, if subsequently needed:

```bash
./run.sh full --device mps
./run.sh compare
./run.sh package-results
```

This reuses matching completed pilot runs and adds seeds 33/44/55 (45 additional runs). Completed runs are skipped only if configuration, code, and data fingerprints agree. Partial runs must be restarted explicitly with `--overwrite`, preferably scoped with `--conditions`, `--folds`, and `--seeds`. Do not use broad overwrite on completed runs unnecessarily.

CUDA server: activate your PyTorch environment, then replace `--device mps` with `--device cuda`. Use `CUDA_VISIBLE_DEVICES=0 ./run.sh pilot --device cuda` to choose a GPU. Run all paired arms on the same device/software stack. This package runs sequentially on one GPU; it does not implement multi-GPU distributed training. GPU kernels may still introduce platform-level numerical variation despite matched seeds.

An alternate data location can be supplied with `--data-root /absolute/path/to/outputs` to validate/smoke/pilot/full. `--output-root` is supported by train/compare/package-results. Default smoke outputs are isolated in `outputs_smoke/` and are never included in pilot comparisons.

## Files to review and return

- `outputs/preflight.json`: source checks and generator-exposure summary.
- `outputs/alpha_*/fold_*/seed_*/metrics.json`: final-checkpoint validation metrics, real-order hash, update counts, exposure and provenance status.
- `history.csv`: component BCE values, validation BCE, exposure and cumulative real-order hashes per epoch.
- `run_configuration.json`, `scaler.json`, `provenance_audit.json`.
- `final_model.pt`, `best_model.pt`: stored locally; excluded from result ZIP unless `--include-models` is requested.
- `best_validation_metrics.json`: secondary best-checkpoint endpoint; do not mix with final-checkpoint means.
- `outputs/comparison/COMPARISON.md`, CSV summaries and paired-fold chart.

`compare` refuses incomplete fold/seed pairs and checks matched initialization, real-example order, updates, exposure, normalization, and evaluation identities. No test-score optimization or automatic significance claim is made.

Return the generated `Fifteen_Subject_A10_A14_CoM_Transformer_Auxiliary_Synthetic_5_Seeds_Results.zip`. No actual pilot results are included in this code package.
