# CoM Transformer: mixed V2 GATE fall/ADL source ratios

Place this folder beside `Mixed_ADL_Fall_DeepONet_V2`, `Mixed_ADL_A14_CompletePass_Gate_V2`, and `Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds` inside `PINN-FallDetection-Init`. The classifier uses **θ and CoM-x at 30 Hz** from the GATE-eligible mixed V2 and separate A14 generators, plus all 459 original real trials. It does not reconstruct a skeleton. It retains the earlier compact 64-frame CoM Transformer, 5 seed values (11, 22, 33, 44, 55), 60 epochs maximum, and 5 subject folds aligned with the mixed generator.

## Reviewed Sun result

The supplied Sun package completed **175/175 runs**. Across the 25 fold/seed runs per condition, the real-only baseline has the highest mean held-out trial balanced accuracy (**0.9652**) and the lowest mean false-positive event rate (**0.2276 per ADL minute**). The closest augmented condition on balanced accuracy, ADL 60:40, reaches **0.9524** and **0.4130** false-positive events/min. Fall-only mixes reach **0.9038–0.9047** balanced accuracy; joint mixes reach **0.9054–0.9154**. No augmentation condition improves the combined primary outcome descriptively. None of the baseline-paired Wilcoxon tests has a Holm-adjusted p-value below 0.05 (smallest **0.375**); five folds give limited statistical power. The full condition table, activity-specific results, checks and limitations are in `FINDINGS.md`.

## Seven conditions: exact windows per 60-window training batch

| Name | Fall real/synthetic | ADL real/synthetic |
| :-- | :-- | :-- |
| `real_only` | 30 / 0 | 30 / 0 |
| `fall_60real_40syn` | 18 / 12 | 30 / 0 |
| `fall_40real_60syn` | 12 / 18 | 30 / 0 |
| `adl_60real_40syn` | 30 / 0 | 18 / 12 |
| `adl_40real_60syn` | 30 / 0 | 12 / 18 |
| `joint_60real_40syn` | 18 / 12 | 18 / 12 |
| `joint_40real_60syn` | 12 / 18 | 12 / 18 |

The ratios describe **windows drawn for every training batch**, not permanent replacement of the real dataset. All real trials remain available in every condition. Real/synthetic pools are balanced across the five falls or three ADLs (within one window) and then across distinct source-trial families; draws with replacement allow small training pools. GATE-eligible candidates from both selected seeds are available; the sampler draws a source family first, then a window, limiting repeated variants of one source. The baseline samples no synthetic windows. Real training trials alone fit the scaler; validation, threshold selection, and testing use only real, disjoint subjects in the generator-aligned fold. The five test subject sets are disjoint from one another; the folds remain paired comparison units across conditions.

## Inputs on Sun

- `../Mixed_ADL_A14_CompletePass_Gate_V2/Mixed_ADL_A14_CompletePass_Gate_V2_Results.zip` (the **V2** GATE report with 2,447 eligible candidate rows).
- `../Mixed_ADL_Fall_DeepONet_V2/Mixed_ADL_Fall_DeepONet_V2_Results.zip` and its `prepared/` directory with 410 real `.npz` arrays.
- `../Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds/Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip`, including its 49 real arrays and generated candidates.

The preparation step verifies both generator ZIP digests against the GATE calibration, hashes each mixed real array, checks folds and eligible candidate identity, and creates `data/` with **459 real + 2,447 eligible synthetic** 30 Hz `.npz` trajectories. It never treats a gate fail, A14 yaw hold, or synthetic source from validation/test as training material. These are the reviewed protocol's screening decisions; confirm their scientific limits before interpreting detector improvement.

```bash
cd ~/PINN-FallDetection-Init/Mixed_ADL_A14_CoM_Transformer_GateV2_Ratios
bash run.sh test
bash run.sh prepare
bash run.sh validate
bash run_sun.sh train
bash run.sh compare
bash run.sh package
```

All scripts use `$HOME/.venv/bin/python`; install `requirements.txt` in that environment if needed. If source files are located elsewhere, set `GATE_RESULTS`, `MIXED_RESULTS`, `MIXED_PREPARED`, and `A14_RESULTS` for `prepare`. `prepare` refuses to overwrite an existing nonempty `data/`. `run_sun.sh train` uses every GPU visible to `nvidia-smi` by default, assigning **one worker per GPU**. To select GPUs or seeds, use, for example:

```bash
SUN_GPU_IDS=0,1,2,3 bash run_sun.sh train 11 22
```

The GPUs must actually be available for your jobs; the launcher does not detect other users' workload. A driver/NVML mismatch stops the launcher before training. Each fold/seed worker runs all seven conditions sequentially, writes a log under `logs/`, and skips completed matching runs. Running `bash run_sun.sh train` again resumes unfinished runs. For a local diagnostic: `bash run.sh train --device cpu --conditions real_only --folds 1 --seeds 11 --max-epochs 1 --steps-per-epoch 1`; rerun that arm with `--overwrite` on the full schedule before comparing.

`compare` requires all **175** runs (7 conditions × 5 folds × 5 seeds). It reports trial-balanced accuracy, sensitivity/specificity, F1, AUROC, AUPRC, false-positive events per ADL minute, sensitivity for each fall, and specificity for each ADL. It compares conditions with real-only using five seed-averaged fold differences and Holm-adjusted Wilcoxon tests. Those five pairs have limited power; inspect direction and consistency, not p-values alone. The operating threshold is selected on real validation trials, never test trials. Test trial probability is the maximum of its window probabilities; the false-alarm event rate is based on all real ADL test windows.

When both conditions have identical fold means for a metric, the paired comparison records `test_status=identical_fold_means` and the neutral result `p_value=1`; a Wilcoxon normal approximation is undefined for an all-zero difference. If fewer than two fold pairs have finite metrics, the comparison records `test_status=insufficient_finite_pairs` and leaves its p-value missing; Holm correction uses only finite p-values. This affects only comparison reporting. After updating `compare_ratios.py`, rerun `bash run.sh compare` and `bash run.sh package`; no model retraining is needed.

`package` writes `Mixed_ADL_A14_CoM_Transformer_GateV2_Ratios_Results.zip`, including code, data manifest/hash provenance, run metrics and predictions, comparison tables, and training histories. By default it excludes `.npz` trajectories and model checkpoints; add `--include-models` if you specifically need checkpoint review. The 30 Hz `data/trials/` arrays remain on your server. The reviewed package has the manifest and predictions needed to audit the reported comparisons, but cannot independently reproduce model training or inspect the trajectory arrays.
