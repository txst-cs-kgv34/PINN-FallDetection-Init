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

## Completed retraining and observed results (December 2026)

The supplied full run has 25 physics checkpoints and held-out evaluations, and ten validation-selected generator pairs with 340 generated A14 candidate trajectories. The new top-two seed indices by fold are **1/3, 1/5, 5/3, 4/3, 2/1** (ordered by validation MSE); these replace the earlier A14 checkpoint rankings. All 25 selections and summaries carry the past-only context and mixed-aligned split protocol tags. The 49 prepared trials represent 13 subjects; S34 and S44 have no A14 trial despite being in the 15-subject fold design.

The mean of the ten selected models' held-out A14 activity summaries is 26.87° θ RMSE, 39.51 cm CoM-x RMSE, and **129.76° unwrapped-yaw RMSE**. This is an equally weighted mean of ten fold/seed summaries, not a pooled trial or sample RMSE. Fold 2 seed 1 has 238.38° held-out yaw RMSE. Fold 5's validation score rests on a single S32 trial, so seed ranking for that fold has limited evidence. See `FINDINGS.md` for per-model scores, denominators, candidate checks, and limitations.

All 340 outputs retain their observed frames and are marked `ungated`. Preliminary review found 89 of 340 generated continuations with yaw displacement opposite to their own source trial, and S49A14T04 has a 53.58° one-frame yaw step already in the preserved observed segment. These are review flags, not results of the complete-pass GATE. Apply all four boundary metrics, normalized RMSE and normalized DTW, and at least five of six kinematic metrics; include yaw direction, unwrapping, and source quality checks before accepting any A14 output.
