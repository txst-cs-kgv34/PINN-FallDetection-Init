# Mixed fall and ADL planar DeepONet: past-only retraining

Seven conditions share a planar θ/CoM-x operator: A10–A13 falls, younger A08 walking, older A08 TUG, and A09 sit/stand. A14 rotation is a separate generator with yaw. This model forecasts from the first 0.40 s of a real trial; it does not make skeleton motion. The existing delayed CartPole residual and controller equations remain unchanged.

## Inputs

Place this folder beside `Fifteen_Subject_DeepONet_A10_A13_Activity_Specific_Physics_V2_5_Seeds` and `ADLSamples` at repository root; `human_subjects_demographics.csv` is also required. The original A10–A13 prepared arrays must exist under the V2 experiment. ADL skeletons are sampled at 30 fps and resampled to the original 100 Hz grid. `prepare.py` also accepts `--adl-zip`.

Excluded: S23A08T01–03 (TUG tracking jumps), S45A09T01 (tracking switch), S49A09T01 and S49A09T04 (incomplete sit/stand). Expected included counts: walking 64, sit/stand 66, older TUG 23, A10 58, A11 64, A12 68, A13 67: 410 trials. The ADL forward frame uses the first five skeleton frames. Check cross-activity frame convention during quality review.

## Run on Sun

Extract this corrected folder fresh. **Retrain all folds and seeds**: previous mixed checkpoints used a one-frame future derivative at the end of context. The separate local `operator_core_mixed.py` slices to observed frames before differentiating; the approved V2 source and physics residual are untouched. The last observed derivative uses a backward difference rather than the first future frame. Training, evaluation, and generation now use identical features.

```bash
source "$HOME/.venv/bin/activate"
python prepare.py
python -m unittest test_context_boundary.py
bash run_remaining.sh train
bash run_remaining.sh evaluate
bash run_remaining.sh generate
bash run_remaining.sh package
```

The script activates `$HOME/.venv/bin/activate`, sets `CUBLAS_WORKSPACE_CONFIG=:4096:8`, and resumes only completed runs tagged with the new context protocol. `train` trains four weights (0, 0.0001, 0.001, 0.01) for each of five folds and five seeds, then selects a nonzero physics weight by validation within each fold/seed. `evaluate` saves held-out physics and data-only comparisons. You may run `train` and `evaluate` on particular seed indices, for example `bash run_remaining.sh train 1 2`; complete all five seeds before generation. Training uses matched initialization within a fold/seed and validation-only early stopping. There is no universal best initial weight.

`generate` runs `select_seeds.py` to rank **physics** seeds by validation forecast MSE, picks two per fold, checks checkpoint digests, and creates exactly ten fold/seed manifests in `generated_top2/`. Optional arguments to `generate` are **fold numbers**, for example `bash run_remaining.sh generate 1 2`. No data-only models generate candidates. Packaging requires all 100 completed arms and all ten selected candidate manifests and produces `Mixed_ADL_Fall_DeepONet_Results.zip`. Generated source subjects belong to each fold's training partition, and candidates are marked **ungated**.

The model horizon is 15 s and CoM-x scale is 1.0 m for walking and TUG. The fixed initial foot pivot's fit to walking and seated phases needs real-data checks. Generation applies a decaying correction to join the real observed segment and forecast. The next quality GATE should apply the agreed complete-pass rule: all four boundary metrics, normalized RMSE and normalized DTW, and at least five of six kinematic metrics, with suitable activity-specific checks. A14 needs yaw and rotation checks too.

## Completed past-only mixed run (December 2026)

The supplied rerun completed all 100 training arms (five folds × five seeds × four weights), 25 validation-only physics-weight choices, 50 held-out evaluations (one selected physics and one matched data-only checkpoint per fold/seed), and ten top-two physics seed generations. The 410 prepared records are A08 walking 64, older A08 TUG 23, A09 sit/stand 66, A10 58, A11 64, A12 68, and A13 67. Six flagged ADL records were excluded. The selected seed indices and weights are recorded in `runs/selected_physics_seeds.json`; selection uses validation forecast MSE, not test error.

| Fold | Two selected physics seeds (weight; validation MSE) | Generated clips |
| ---: | :-- | ---: |
| 1 | 4 (0.01; 1.0859), 3 (0.01; 1.1138) | 526 |
| 2 | 3 (0.01; 1.0032), 1 (0.0001; 1.0157) | 550 |
| 3 | 2 (0.001; 0.7063), 4 (0.001; 0.8175) | 556 |
| 4 | 4 (0.001; 1.1886), 1 (0.001; 1.3077) | 550 |
| 5 | 4 (0.01; 1.1910), 3 (0.01; 1.2026) | 520 |

The ten selected models generated **2,702 ungated candidate files**: 1,700 fall and 1,002 non-fall. They reuse 410 distinct real source trials across eligible folds and seeds; these are conditional continuations, not 2,702 independent motions. The held-out comparison against matched data-only seeds is activity dependent. Across the selected ten pairs, physics lowered TUG θ and x trial-mean RMSE by approximately 6.5% each, but raised A10 θ and x by 6.5% and 9.5%, and A11 θ and x by 8.1% and 20.7%. Walking x barely changed while walking θ worsened. See `FINDINGS.md` for the complete matched table, denominators, limitations, and gate priorities.

The packaged `prepared/manifest.json` documents source preparation, but the package does **not** include the 410 prepared source arrays. Therefore this archive alone cannot establish real-versus-generated shape metrics or complete-pass quality status. Apply the agreed complete-pass GATE (all four boundary continuity metrics; normalized RMSE and normalized DTW; at least five of six kinematic metrics) to each candidate using the appropriate real training data and subject partitions before detector augmentation. A14 yaw candidates remain in the separate rotation experiment.
