# Mixed ADL/A14 CoM Transformer: Sun detector results

Reviewed the supplied `Mixed_ADL_A14_CoM_Transformer_GateV2_Ratios_Results.zip` (SHA-256 `f4f75aa449ba8d4cb9c6bdfc0fdae6a7b369ba2dfe000d4e76141441ff6559d8`). **All 175 planned runs completed:** seven training conditions × five subject folds × five seeds (11, 22, 33, 44, 55). The model uses 64-frame θ/CoM-x windows, 30 fall and 30 ADL windows in each training batch, and real-only held-out validation/test sets. The ratios below describe **batch sampling**, not replacement or deletion of real trials. The test operating threshold is chosen on real validation trials in each run.

## Held-out test comparison

Entries are the **mean over 25 fold/seed runs** per condition. Each fold's five seeds reuse its held-out subjects; these 25 runs are not 25 independent subject samples. Lower false-positive events per ADL minute is better; higher values are better for the other metrics.

| Fall real/synthetic; ADL real/synthetic | Trial balanced accuracy | Fall sensitivity | ADL specificity | Trial F1 | Trial AUROC | False-positive events / ADL min |
| :-- | --: | --: | --: | --: | --: | --: |
| **Real-only: 30/0; 30/0** | **0.9652** | **0.9642** | **0.9663** | **0.9739** | **0.9829** | **0.2276** |
| Fall 60:40; ADL real-only | 0.9047 | 0.9004 | 0.9089 | 0.9196 | 0.9773 | 0.5848 |
| Fall 40:60; ADL real-only | 0.9038 | 0.8990 | 0.9086 | 0.9204 | 0.9758 | 0.5893 |
| Fall real-only; ADL 60:40 | 0.9524 | 0.9580 | 0.9469 | 0.9652 | 0.9822 | 0.4130 |
| Fall real-only; ADL 40:60 | 0.9462 | 0.9603 | 0.9320 | 0.9625 | 0.9828 | 0.5076 |
| Fall 60:40; ADL 60:40 | 0.9154 | 0.8990 | 0.9318 | 0.9237 | 0.9813 | 0.4314 |
| Fall 40:60; ADL 40:60 | 0.9054 | 0.8808 | 0.9301 | 0.9119 | 0.9771 | 0.4366 |

**Real-only is the best mean condition for balanced accuracy, sensitivity, specificity, F1, AUROC, and the false-alarm event rate.** ADL 40:60 has the highest mean trial AUPRC, **0.993400 versus 0.993362** for real-only, a difference of **0.000038**; its balanced accuracy and false-alarm rate are worse. No synthetic placement gives a useful combined gain in these results. ADL 60:40 is the closest tested augmented condition on balanced accuracy (−0.0128 versus baseline). Adding synthetic falls lowers balanced accuracy by about **0.050–0.061** in the joint and fall-only conditions; for the two fall-only mixes the decreases are **0.0605** and **0.0614**.

The fall 60:40 mix has lower fold-averaged balanced accuracy than baseline in **all five folds**. The fall 40:60 and both joint mixes are lower in **four of five folds**; ADL 60:40 is lower in four and ADL 40:60 in three. Baseline fold means are **0.9759, 0.9800, 0.9559, 0.9536, 0.9606**. The lowest fold mean, **0.8034**, occurs in fold 3 for the joint 40:60 condition, versus **0.9559** for baseline in that fold.

### Activity-specific effects

Baseline A14 sensitivity is **0.9733**; fall-only mixes give **0.8631–0.8756**, and joint mixes **0.8338–0.8391**. Baseline A10 sensitivity is **0.9118**. ADL 40:60 gives a small A10 increase to **0.9227**, while its overall false-alarm rate more than doubles versus baseline. For the non-fall activities, baseline walking specificity is **0.9048**; it falls to **0.8190–0.8740** under all six augmented conditions. Baseline TUG specificity is **0.9920**; sit/stand specificity stays **1.0000** in the baseline and both ADL-only mixes. The activity means are averaged over the same 25 repeated fold/seed evaluations.

Recomputing false-alarm events from the saved test-window predictions yields **23 events** across the 25 baseline evaluations: **22 walking, one TUG, zero sit/stand**. The fall-only conditions have **78 events each**; ADL-only 60:40 has **40** and ADL-only 40:60 has **53**. These counts include repeated evaluations of each held-out trial across five seeds. The table's per-minute figures average **run-specific rates**, so they are not obtained by dividing these pooled event counts by pooled minutes.

## Paired inference

The supplied comparison uses **five seed-averaged fold pairs** for each augmented condition versus real-only and applies Holm correction across six conditions **within each metric**. All **90** comparison rows have finite p-values; three identical-fold-mean comparisons are explicitly recorded as neutral (`p=1`). The smallest unadjusted p-value is **0.0625** and the smallest Holm-adjusted p-value is **0.375**. No comparison meets a 0.05 adjusted threshold. Five paired folds limit power, and multiple reported metrics are exploratory. The consistent descriptive baseline advantage, particularly versus fall augmentation, should be reported alongside this statistical limit rather than as a formal significance claim.

## Data and run audit

The `data/dataset_manifest.csv` has **2,906 unique sample IDs**: **306 real falls, 153 real ADLs, 1,741 gate-eligible synthetic falls, and 706 gate-eligible synthetic ADLs**. Every one of the **2,447** synthetic `(fold, source trial, generator seed)` keys matches an eligible row in the supplied V2 gate report. The manifest's gate archive digest matches that report. The 21 real subjects are divided into five disjoint outer test sets, with no synthetic source subject in the same fold's validation or test set.

Each of the 175 packaged runs has a distinct condition/fold/seed key, the configured 30/30 batch class totals and exact real/synthetic quotas, and real-only validation/test predictions. The **25 fold/seed groups share identical initialization hashes across conditions**; each fold shares the same real-only scaler across its 35 runs. All runs share one prepared-data digest and one configuration digest, use CUDA, and report 18–60 completed epochs. Recomputed test confusion counts, the validation-threshold decisions, all three ADL specificities, and false-positive event rates from the saved predictions match the corresponding metrics.

| Fold | Real train | Real validation | Real test | Eligible synthetic candidates for training |
| --: | --: | --: | --: | --: |
| 1 | 295 | 70 | 94 | 494 |
| 2 | 304 | 62 | 93 | 513 |
| 3 | 310 | 58 | 91 | 477 |
| 4 | 314 | 67 | 78 | 469 |
| 5 | 298 | 58 | 103 | 494 |

The real-trial counts repeat across folds as their subjects change roles and should not be summed as independent trials. The classifier source includes eligible **A14 rotation trajectories from the separate generator**, but the detector uses only θ/x, not yaw. Its evaluation therefore cannot establish that generated yaw is plausible. TUG has few eligible distinct source trials in some folds (five in folds 2 and 3); sampling with replacement can repeat these families frequently. The result ZIP excludes the **30 Hz signal arrays and trained checkpoints**. Its predictions and metadata support the audit above, but independent signal inspection or training reproduction needs the arrays and checkpoints on Sun.

## Conclusion

For this dataset and fixed 30/30 batch design, **keep real-only as the observed best detector baseline**. The ADL-only 60:40 mix is the least damaging augmentation among those tested, but does not outperform baseline on mean balanced accuracy or false alarms. The complete-pass GATE screens synthetic trajectories against train-calibrated limits; passing it is not evidence that augmentation improves the held-out detector. A further experiment should follow a specific diagnostic question, such as why walking false positives and A14 sensitivity deteriorate, rather than assume a higher synthetic share will help.
