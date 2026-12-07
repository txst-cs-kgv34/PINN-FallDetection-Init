# A14 rotation DeepONet: aligned, past-only retraining

This A14-only experiment provides 49 prepared A14 trials. Train 25 rotation physics models (five subject folds × five seeds), select the best two validation seeds within each fold, and generate θ/CoM-x/unwrapped-yaw continuations. No A10–A13 planar data or checkpoints are included. The rotation physics residual, architecture, 100 Hz grid, and 0.40 s context duration are unchanged. This model produces trajectories, not a 32-joint skeleton.

**This corrected release contains no usable trained checkpoints.** Previous checkpoints were trained with a context derivative that read the first forecast frame; their validation partitions also differed from the mixed experiment. The source configuration is retained as `source_experiment.json`, and the original archive digest as `SOURCE_PROVENANCE.json`. Do not reuse old A14 checkpoints or the former top-two seed indices. The new `experiment.json` aligns A14's young training, validation, and test subjects with the mixed experiment's young partitions; the mixed experiment has additional older ADL subjects. No A14 physics residual was changed.

## Run on Sun

Extract this corrected folder fresh beside `Mixed_ADL_Fall_DeepONet` in `PINN-FallDetection-Init`. The ZIP already includes prepared arrays. If reproducing preparation from raw trials, first check the external paths in `experiment.json` and run `python validate_setup.py` and `python prepare_data.py --mode full --overwrite` in the active environment. Then:

```bash
source "$HOME/.venv/bin/activate"
python validate_prepared_data.py --mode full
python -m unittest test_context_boundary.py
bash run.sh train
bash run.sh evaluate
bash run.sh select
bash run.sh generate --device cuda
bash run.sh package
```

`run.sh` activates `$HOME/.venv/bin/activate` and exports `CUBLAS_WORKSPACE_CONFIG=:4096:8`. `train` uses `--mode full`; it also evaluates each trained model on its held-out subjects. `evaluate` aggregates these evaluations. Run a single fold's selected generation with `bash run.sh generate --fold 1 --device cuda` after selecting all 25 seeds.

`select.py` requires all 25 corrected, aligned rotation runs and ranks their **physics** checkpoints by validation forecast MSE only; test metrics do not enter ranking. `generate.py` verifies the selection and checkpoint digests and writes only the ten selected fold/seed pairs to `generated_top2/`. Source trials must be training subjects in both A14 and mixed folds. Every candidate is **ungated**. Packaging requires all 25 checkpoints and all ten selected candidate manifests, and produces `Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip`.

The last observed derivative now uses a backward difference at frame 40, calculated only over frames 0–40. Training, evaluation, and generation use the same context builder. Confirm the frozen `MIXED_SPLITS.json` matches the mixed experiment's actual subject splits before using both generators in one detector study. The generated trajectories still require the complete-pass quality GATE and careful yaw plausibility review.
