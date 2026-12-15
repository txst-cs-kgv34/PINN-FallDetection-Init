# FINDINGS — fall-detector scarcity with frozen DeepONet synthetic falls

## What was tested and verified

The supplied Sun results archive completed the full **5 outer folds × 5 real-fall subject tiers (10, 8, 6, 4, 2) × 9 synthetic doses (0–80%, step 10) × 5 model seeds (11, 22, 33, 44, 55) = 1,125 detector trainings**. There are 1,125 training-completion records, histories, test-trial prediction files, and two-threshold metrics files; `outputs/comparison/STATUS.json` reports no missing runs. This review independently checked 225 scenario plans: train/validation/test sample IDs are disjoint, real validation/test IDs stay fixed across all tiers and doses within each fold, synthetic selections are nested across doses, and counts match the manifests. The five seeds are repeated model initializations for the *same* nested subject selection within each fold, not five independent scarcity-subject samples.

The generators were frozen: only the **detector** real-fall training pool was reduced. All real training ADL trials remain in every scenario; there are no synthetic ADL training samples. Each fold uses 10 fall-cohort training subjects, 2 validation subjects, and 3 test subjects, plus assigned non-fall subjects. The detector uses 30 Hz θ and CoM-x, a 64-frame Transformer window, one final window per fall trial, and at most four training windows per real ADL trial. Each synthetic dose is a percentage of the **full ten-subject real fall count in its fold**, not a percentage of the detector training pool. Doses add unique synthetic fall candidate IDs, rather than replacing real falls. Training sampled from the resulting window pool with replacement for 32 batches of 60 per epoch and selected the checkpoint on real-validation window BCE. Both a fixed 0.5 threshold and a threshold maximizing **real-validation trial balanced accuracy** are reported. The latter is chosen independently for each trained run, without test-threshold tuning.

Training pool sizes (ranges across the five folds):

| Retained real-fall subjects | Real fall windows | Real ADL trials | Real ADL train windows | Synthetic fall windows at 10% / 20% / 80% |
|---:|---:|---:|---:|---:|
| 10 | 197–211 | 95–108 | 378–432 | 20–21 / 39–42 / 158–169 |
| 8 | 154–177 | 95–108 | 378–432 | 20–21 / 39–42 / 158–169 |
| 6 | 108–129 | 95–108 | 378–432 | 20–21 / 39–42 / 158–169 |
| 4 | 67–90 | 95–108 | 378–432 | 20–21 / 39–42 / 158–169 |
| 2 | 38–46 | 95–108 | 378–432 | 20–21 / 39–42 / 158–169 |

Thus, at the two-subject tier the 80% dose adds 158–169 synthetic falls alongside only 38–46 real falls: synthetic examples comprise roughly 78–81% of the *selected fall pool*. The 10% dose adds 20–21 synthetic falls, about 30–36% of that two-subject fall pool. These counts are trial-endpoint windows; they are not independent human subjects.

## Principal result

**No synthetic dose consistently restores the two-subject detector to the ten-subject real-only reference while keeping false alarms under control.** At the fixed 0.5 operating point, 10% synthetic at two subjects lifts mean held-out fall sensitivity **0.874 → 0.915** and F1 **0.923 → 0.938**, but mean false alarms rise **10.1 → 24.4 per recorded ADL hour** and trial FPR **0.025 → 0.060**; balanced accuracy changes only **0.924 → 0.927**. The 20% dose yields similar sensitivity **0.917**, with **27.8/hour** and balanced accuracy **0.925**. At the independently validation-selected threshold, two-subject 10% changes balanced accuracy **0.914 → 0.925**, F1 **0.918 → 0.931**, sensitivity **0.878 → 0.896**, and alarms **19.4 → 18.1/hour**, but improves balanced accuracy in only **3 of 5** folds. It remains below the ten-subject real-only reference (**0.966** fixed; **0.961** validation-selected balanced accuracy).

With 8 or 10 real-fall training subjects, the real-only baseline is already strong and additions mostly worsen balanced accuracy and/or false alarms. The 70% and 80% doses do not show a credible recovery trend; at two subjects, 80% yields **0.882** balanced accuracy and **58.9 alarms/hour** at 0.5, or **0.887** and **34.4/hour** after validation thresholding. The 8-subject real-only score exceeds the 10-subject score in this fixed nested selection; results are not required to be monotonic in subject count.

## Full dose matrix

Each value is the arithmetic mean of five **seed-averaged fold** values (not a pooled prediction estimate). “BA” is test trial balanced accuracy; “sens.” is trial fall sensitivity; “FA/h” is positive-run alarm events divided by recorded test ADL clip hours. Lower FA/h is better. The “validation” columns use the threshold chosen only from real validation trials. `outputs/comparison/summary.csv` contains corresponding across-fold SD, trial precision, F1, and average precision; `paired_fold_differences.csv` contains matched per-fold deltas.

| Subjects | Dose (%) | 0.5 BA | 0.5 sens. | 0.5 FA/h | Validation BA | Validation sens. | Validation FA/h |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0 | 0.966 | 0.964 | 12.5 | 0.961 | 0.964 | 15.9 |
| 10 | 10 | 0.948 | 0.960 | 25.2 | 0.950 | 0.952 | 19.4 |
| 10 | 20 | 0.950 | 0.959 | 22.9 | 0.949 | 0.943 | 18.0 |
| 10 | 30 | 0.952 | 0.954 | 19.4 | 0.940 | 0.931 | 19.6 |
| 10 | 40 | 0.941 | 0.948 | 26.2 | 0.930 | 0.905 | 18.2 |
| 10 | 50 | 0.941 | 0.957 | 29.5 | 0.936 | 0.903 | 11.9 |
| 10 | 60 | 0.940 | 0.960 | 31.6 | 0.942 | 0.909 | 9.8 |
| 10 | 70 | 0.927 | 0.955 | 41.0 | 0.925 | 0.912 | 24.3 |
| 10 | 80 | 0.931 | 0.951 | 34.6 | 0.930 | 0.895 | 13.5 |
| 8 | 0 | 0.971 | 0.964 | 9.2 | 0.969 | 0.961 | 9.0 |
| 8 | 10 | 0.945 | 0.952 | 25.3 | 0.945 | 0.942 | 20.9 |
| 8 | 20 | 0.942 | 0.958 | 29.3 | 0.947 | 0.937 | 17.0 |
| 8 | 30 | 0.943 | 0.955 | 27.2 | 0.948 | 0.941 | 17.2 |
| 8 | 40 | 0.940 | 0.951 | 27.1 | 0.934 | 0.916 | 18.2 |
| 8 | 50 | 0.935 | 0.947 | 30.1 | 0.931 | 0.903 | 16.5 |
| 8 | 60 | 0.944 | 0.952 | 26.2 | 0.936 | 0.907 | 14.4 |
| 8 | 70 | 0.940 | 0.955 | 30.2 | 0.934 | 0.919 | 20.5 |
| 8 | 80 | 0.910 | 0.951 | 50.6 | 0.902 | 0.892 | 33.1 |
| 6 | 0 | 0.966 | 0.966 | 13.0 | 0.965 | 0.964 | 13.5 |
| 6 | 10 | 0.944 | 0.955 | 25.8 | 0.943 | 0.941 | 21.5 |
| 6 | 20 | 0.935 | 0.949 | 29.8 | 0.937 | 0.939 | 24.6 |
| 6 | 30 | 0.924 | 0.940 | 34.9 | 0.921 | 0.918 | 27.9 |
| 6 | 40 | 0.937 | 0.957 | 32.0 | 0.927 | 0.910 | 21.4 |
| 6 | 50 | 0.929 | 0.950 | 35.7 | 0.922 | 0.894 | 18.2 |
| 6 | 60 | 0.935 | 0.953 | 35.7 | 0.929 | 0.898 | 16.6 |
| 6 | 70 | 0.923 | 0.954 | 41.1 | 0.912 | 0.887 | 23.6 |
| 6 | 80 | 0.912 | 0.949 | 50.3 | 0.901 | 0.886 | 32.3 |
| 4 | 0 | 0.956 | 0.950 | 14.7 | 0.960 | 0.950 | 11.2 |
| 4 | 10 | 0.943 | 0.945 | 22.9 | 0.940 | 0.933 | 19.7 |
| 4 | 20 | 0.933 | 0.942 | 28.6 | 0.930 | 0.924 | 25.9 |
| 4 | 30 | 0.929 | 0.948 | 36.2 | 0.924 | 0.913 | 24.3 |
| 4 | 40 | 0.919 | 0.940 | 37.9 | 0.928 | 0.904 | 19.0 |
| 4 | 50 | 0.912 | 0.949 | 47.8 | 0.911 | 0.908 | 31.8 |
| 4 | 60 | 0.933 | 0.952 | 32.9 | 0.928 | 0.894 | 15.1 |
| 4 | 70 | 0.918 | 0.956 | 46.6 | 0.910 | 0.896 | 28.3 |
| 4 | 80 | 0.903 | 0.932 | 48.4 | 0.911 | 0.893 | 26.3 |
| 2 | 0 | 0.924 | 0.874 | 10.1 | 0.914 | 0.878 | 19.4 |
| 2 | 10 | 0.927 | 0.915 | 24.4 | 0.925 | 0.896 | 18.1 |
| 2 | 20 | 0.925 | 0.917 | 27.8 | 0.920 | 0.884 | 17.8 |
| 2 | 30 | 0.902 | 0.913 | 42.9 | 0.917 | 0.879 | 17.6 |
| 2 | 40 | 0.903 | 0.912 | 41.3 | 0.916 | 0.878 | 19.0 |
| 2 | 50 | 0.897 | 0.914 | 47.7 | 0.911 | 0.877 | 22.9 |
| 2 | 60 | 0.902 | 0.916 | 43.6 | 0.892 | 0.849 | 24.6 |
| 2 | 70 | 0.892 | 0.912 | 49.8 | 0.883 | 0.847 | 30.0 |
| 2 | 80 | 0.882 | 0.920 | 58.9 | 0.887 | 0.866 | 34.4 |

The test average precision (labeled `trial_auprc` in the CSV, calculated by sklearn average precision) for the two-subject tier is **0.978** real-only, **0.983** at 10–20%, and **0.978** at 80%. For the ten-subject real-only reference it is **0.994**. Average precision is threshold independent; its small two-subject increase does not resolve the threshold-dependent alarm tradeoff. Across-fold SD of fixed-threshold balanced accuracy is **0.049** for two-subject real-only and **0.036** for two-subject 10%; this SD is **not** a confidence interval.

## Fold consistency and false alarms

Matched two-subject 10% minus two-subject 0% differences, calculated after averaging the five model seeds **inside each fold** (percentage points for BA, sensitivity, and trial FPR):

| Fold | 0.5 ΔBA pp | 0.5 Δsensitivity pp | 0.5 Δtrial FPR pp | 0.5 ΔFA/h | Validated ΔBA pp | Validated Δsensitivity pp | Validated Δtrial FPR pp | Validated ΔFA/h |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | -3.0 | -1.2 | +4.7 | +19.3 | -5.5 | -10.3 | +0.7 | +2.8 |
| 2 | -0.9 | +2.8 | +4.6 | +15.1 | +6.1 | +2.4 | -9.7 | -34.1 |
| 3 | +4.3 | +9.8 | +1.2 | +7.6 | +4.0 | +9.2 | +1.2 | +7.6 |
| 4 | +2.7 | +3.5 | -1.9 | -8.4 | +3.1 | +2.5 | -3.8 | -21.0 |
| 5 | -1.8 | +5.6 | +9.1 | +38.2 | -1.8 | +5.6 | +9.1 | +38.2 |

The two-subject validation-calibrated result is driven partly by fold 2, where the real-only validation threshold produced many ADL false positives, and the 10% condition reduced them; folds 1 and 5 move in the opposite direction. A shift in the operating threshold is therefore part of the observed benefit. In a direct audit of alarm *events* over the same 25 fold/seed test evaluations, the two-subject 10% condition counted **50 versus 17** real-only events at 0.5, but **39 versus 41** using individually validation-selected thresholds. Those 25 evaluations repeatedly score the same fold test clips, so these counts are diagnostics, not 25 independent exposure samples.

Across the five distinct fold test splits there are just **0.3943 hours (23.66 minutes) of recorded ADL clips**; individual folds span 0.0477–0.1056 hours. “False alarms per hour” is a normalized laboratory-clip rate, **not** a demonstrated continuous-monitoring hourly rate. ADL windows overlap; trial FPR and alarm-start events answer different questions. A few extra events on a short fold can materially change the reported hourly value. Test sample IDs are distinct across the five outer folds, while their training/validation cohorts and the experimental design overlap; these are five cross-validation folds, not an independent external cohort.

## Activity-level errors

The table below aggregates test-trial confusion counts across five folds and five seeds for the fixed 0.5 threshold, for diagnostic *descriptive* comparison only. Because the same test clips recur across seeds within each fold, these percentages are **not independent-subject estimates**. Sensitivity is shown for falls; false-positive rate is shown for ADLs. The two-subject real-only and 10% / 80% conditions use identical test trials.

| Test activity | Metric | 10-subject real-only | 2-subject real-only | 2-subject 10% | 2-subject 80% |
|---|---|---:|---:|---:|---:|
| A10 | Fall sensitivity | 92.1% | 86.6% | 86.2% | 87.9% |
| A11 | Fall sensitivity | 95.0% | 82.8% | 90.9% | 92.2% |
| A12 | Fall sensitivity | 99.4% | 87.6% | 92.9% | 92.9% |
| A13 | Fall sensitivity | 96.7% | 89.0% | 94.9% | 92.2% |
| A14 | Fall sensitivity | 98.4% | 91.8% | 91.4% | 94.3% |
| A08_TUG | False-positive rate | 4.3% | 4.3% | 12.2% | 27.8% |
| A08_WALK | False-positive rate | 6.2% | 3.8% | 8.4% | 23.4% |
| A09_SITSTAND | False-positive rate | 0.0% | 0.0% | 2.1% | 5.2% |

For the two-subject 10% fixed-threshold model, gains concentrate in A11–A13 while A10 and A14 do not improve. The false-positive increase is visible particularly in older TUG and walking; the 80% dose worsens these ADL false-positive rates further. The present package has θ/x trajectories but does not establish camera-to-CoM error, deployment prevalence, or prospective alarm burden.

## What the design can and cannot establish

1. **Subject partitioning:** The detector train/validation/test sample-ID sets are disjoint for every scenario. The synthetic IDs belong to the matching generator fold and originate from its original training-subject partition. This is consistent with a held-out detector validation/test comparison. Original upstream generator/checkpoint provenance and complete GATE decisions are dependencies of the prior prepared data package rather than independently rerun here.
2. **Scarcity definition:** At the two-subject detector tier, synthetic sources from the other eight generator-training subjects are deliberately retained. For 10% dose, **14–17 of 20–21** synthetic examples per fold originate from subjects whose real falls are absent from that detector tier. At 80%, **123–132 of 158–169** do. This is valid for the stated **frozen-generator, detector-only** question, but cannot demonstrate learning fall synthesis from two subjects. Source variants are also not independent observations.
3. **Unequal effective fall exposure:** Uniform sampling from the selected pool changes class prevalence and the expected number of fall draws as synthetic examples are added. Fixed update budget prevents extra batches per epoch but does not equate fall-class draw frequency, real-fall reuse, or early-stopped total updates. A performance change cannot yet be credited uniquely to new synthetic motion rather than class weighting or exposure.
4. **Limited selection and evaluation:** There is only one nested scarcity-subject ordering per fold. Five seeds measure initialization variability, not variability in which subjects are scarce. Both generator and detector development have already inspected these folds; choosing the “best” synthetic dose using their test scores would be exploratory. Model selection uses validation BCE and the second threshold uses validation balanced accuracy; neither guarantees an acceptable false-alarm target.
5. **Laboratory end-point evaluation:** The fall trial contributes its known final window and the ADL trial is scored by a maximum over its windows. This evaluates clip-level detection from already segmented trials. It is not a streaming early-warning/recognition benchmark, and the ADL test time is too short to extrapolate a stable real-life hourly alarm rate.

## Decision and follow-up experiments

**Current decision:** The completed study does not support a general claim that these synthetic falls solve detector fall-data scarcity. At best it identifies a *hypothesis* of a small two-subject, low-dose benefit with validation thresholding, alongside inconsistent fold behavior and an operating-point-dependent false-alarm tradeoff. There is no reason to run doses above 80% on the same protocol: the existing higher doses trend downward. The present 1,125 runs need no rerun simply to complete this analysis.

Further experiments are required **before making a scarcity-recovery or practical false-alarm claim**, in this priority order:

1. **Repeated subject subsets with a matched non-synthetic control.** At minimum repeat the two- and four-subject tiers with several independent nested subject selections within each outer fold. Pair each selection, initialization, and fixed validation/test set across: real-only; 10% and 20% synthetic; and a same-budget real-fall oversampling control with matched expected fall draw count. Keep original ten-subject real ADLs fixed. Report paired fold/subset effects and uncertainty at the subject/outer-fold level, not a seed-based significance test. This isolates repeatability and separates synthetic content from simply increasing fall exposure.
2. **Predeclare a validation-only dose and alarm operating rule.** Choose dose and threshold on training/validation subjects, such as maximizing sensitivity subject to an upper bound on real-validation ADL alarms, then evaluate once on fresh held-out subjects or a genuinely independent dataset. Reusing the already examined test folds for the final selection would not be confirmatory. Because current validation BA thresholds can vary widely, report calibration and the sensitivity/false-alarm tradeoff rather than one headline value.
3. **Only if claiming an end-to-end two-subject scarcity solution:** retrain both DeepONet generator arms for each scarcity subset using only its permitted fall-source subjects; regenerate and reapply the same GATE using permitted calibration data. This is substantially larger than the present detector-only experiment, but necessary to remove information about withheld detector fall subjects from synthetic training inputs.
4. **Before deployment claims:** collect much longer, independent real ADL monitoring with realistic event prevalence, test causal rolling windows rather than end-of-trial fall windows, and include camera/pose-to-CoM estimation error and missing-tracking cases. False alarms per hour and early event latency must be measured prospectively; 23.66 laboratory minutes across fold splits cannot support a field rate.

## Reproducibility and source tables

- `prepared/plans.json` and `prepared/scenario_counts.csv`: exact subject pools, trial IDs and counts for all 225 scenarios; `prepared/input_audit.json` records the manifest and array hashes.
- `outputs/comparison/all_runs.csv`: 2,250 threshold rows (two evaluations per training); `fold_means.csv` and `summary.csv`: seed-within-fold aggregation and five-fold descriptive SD.
- `outputs/comparison/paired_differences.csv` and `paired_fold_differences.csv`: same-tier, same-seed comparisons; `full_real_reference.csv`: comparisons with ten-subject real-only run.
- `outputs/fold_*/subjects_*/syn_*/seed_*/`: run history, thresholds, subject/activity confusion counts and real test predictions. Checkpoint weights and source trajectory arrays are not included in the standard results package; remain on Sun.

No inferential significance test or confidence interval is asserted. The dose curves and fold averages describe these specific splits, short clips, and frozen synthetic pool.
