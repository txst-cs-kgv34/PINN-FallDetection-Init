# Joint-subject-scarcity V2: reviewed findings

## Result in one paragraph

All **1,375 training runs** (five folds × five nested real-subject tiers × eleven synthetic-fall additions × five seeds) were evaluated. The real-only detector was strongest on mean held-out trial F1 at the fixed 0.5 threshold for **every tier**. Adding synthetic falls usually caught more real falls at 0.5, but mislabeled more real young ADLs as falls; F1 and accuracy declined. A validation-selected threshold reduced the extra false positives in many synthetic scenarios but often raised false negatives. The apparent exception is the **two-subject, 20% synthetic** cell compared with its *own tuned-threshold* real-only cell: F1 rose from 86.9% to 88.6%. This happened in only **two of five folds** and did **not** exceed the two-subject real-only result at the fixed 0.5 threshold (89.4% F1). These findings do not demonstrate reliable recovery from fall-data scarcity.

## Audit and evaluation unit

`outputs/comparison/STATUS.json` reports 1,375/1,375 completed runs, with no missing results. `prepared/plans.json` contains 275 scenarios; within each fold all 55 scenarios have identical real-only validation and test trial IDs. All 1,375 training histories were inspected: in every one of 42,959 epochs, exactly **960 fall** and **960 real ADL** windows were drawn. The fall portion includes real and synthetic windows according to the scenario. This verifies balanced *training draws*, not equal underlying trial counts.

| Fold | Real test falls | Real test ADLs | Total real test trials | Recorded ADL hours |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 64 | 102 | 166 | 0.228 |
| 2 | 58 | 119 | 177 | 0.318 |
| 3 | 59 | 100 | 159 | 0.241 |
| 4 | 57 | 100 | 157 | 0.239 |
| 5 | 68 | 119 | 187 | 0.317 |

Trial predictions aggregate a real ADL's overlapping windows by **maximum fall probability**; a real fall uses one final window. **FP** counts real ADL trials classified as falls; **FN** counts real fall trials classified as ADLs. Accuracy, precision, fall recall, and F1 below are means of five seed results within each fold, then means across five folds. FP and FN are mean counts **per fold's real test set**, not percentages or sums over all 25 fits. False-positive rate uses FP/(FP+TN); false-negative rate uses FN/(FN+TP). The separately reported alarm-events/hour count uses positive-run transitions across ADL windows and only 0.23–0.32 recorded ADL hours per fold, so it is a secondary experimental rate rather than a field deployment estimate.

## Slide-ready primary comparisons

All percentages in this table refer to test **trial-level** metrics. A synthetic addition of 100% means added synthetic falls equal the full ten-subject real fall trial count for that fold; real falls remain in training. The threshold is applied to predicted fall probability.

| Real subject tier | Added synthetic | Threshold | Accuracy | Fall recall | Precision | Fall F1 | FP/test set | FN/test set |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 0% | 0.5 | 97.2% | 95.9% | 96.4% | 96.1% | 2.24 | 2.60 |
| 10 | 10% | 0.5 | 95.3% | 97.3% | 90.6% | 93.8% | 6.24 | 1.76 |
| 10 | 50% | 0.5 | 91.2% | 97.3% | 82.1% | 88.9% | 13.12 | 1.68 |
| 10 | 100% | 0.5 | 88.2% | 97.6% | 76.6% | 85.7% | 18.28 | 1.52 |
| 2 | 0% | 0.5 | 92.2% | 89.5% | 90.5% | 89.4% | 6.72 | 6.40 |
| 2 | 10% | 0.5 | 88.8% | 93.5% | 80.8% | 86.2% | 14.68 | 4.00 |
| 2 | 20% | 0.5 | 89.5% | 94.1% | 81.2% | 86.8% | 13.92 | 3.60 |
| 2 | 50% | 0.5 | 86.1% | 95.6% | 74.4% | 83.4% | 20.60 | 2.72 |
| 2 | 100% | 0.5 | 84.2% | 97.6% | 70.5% | 81.7% | 25.20 | 1.52 |

At ten subjects, adding 10% at 0.5 reduced mean missed falls by 0.84 per test set but added **4.00** false-positive ADL trials and lowered F1 by 2.3 percentage points. At two subjects, adding 20% reduced missed falls by **2.80** but added **7.20** false positives and lowered F1 by 2.6 points. At 100% addition, test F1 was lower than the same-tier 0% baseline at all five tiers and both threshold rules. The complete 110-row table for all tiers and additions is `outputs/comparison/PPT_test_metrics_by_scenario.csv`.

| Real subject tier | 0% F1 at 0.5 | 20% F1 at 0.5 | 100% F1 at 0.5 | 0% tuned F1 | 20% tuned F1 | 100% tuned F1 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 96.1% | 92.5% | 85.7% | 95.5% | 92.4% | 88.8% |
| 8 | 94.8% | 91.4% | 84.7% | 93.8% | 92.0% | 88.0% |
| 6 | 94.7% | 90.3% | 84.1% | 94.4% | 91.8% | 89.3% |
| 4 | 92.9% | 88.4% | 84.2% | 93.4% | 90.4% | 87.5% |
| 2 | 89.4% | 86.8% | 81.7% | 86.9% | 88.6% | 85.6% |

## Validation-selected threshold: values and tradeoffs

The alternate threshold is chosen **separately for each fold, seed, and scenario**, maximizing balanced accuracy on **real validation trials**; it is never fitted on test labels. There is no one universal tuned threshold. Across all 1,375 fits its median was **0.929**, with first–third quartiles **0.816–0.978**. A median is descriptive; applying that median to a different run would not reproduce the reported results. `outputs/comparison/PPT_validation_thresholds_by_run.csv` contains every exact threshold and corresponding test metrics.

| Tier | Addition | Tuned threshold median [Q1–Q3] | Tuned accuracy | Tuned fall recall | Tuned F1 | Tuned FP/test set | Tuned FN/test set |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | 0% | 0.500 [0.500–0.500] | 96.7% | 95.4% | 95.5% | 2.64 | 2.92 |
| 10 | 10% | 0.845 [0.500–0.978] | 95.1% | 90.9% | 92.9% | 2.60 | 5.60 |
| 10 | 50% | 0.954 [0.895–0.985] | 93.4% | 87.3% | 90.2% | 3.28 | 7.88 |
| 10 | 100% | 0.920 [0.842–0.984] | 92.1% | 88.3% | 88.8% | 6.08 | 7.28 |
| 2 | 0% | 0.816 [0.045–0.976] | 90.0% | 87.7% | 86.9% | 9.60 | 7.68 |
| 2 | 10% | 0.912 [0.412–0.968] | 90.5% | 89.4% | 87.2% | 9.44 | 6.48 |
| 2 | 20% | **0.719 [0.422–0.954]** | **91.5%** | **91.3%** | **88.6%** | **8.84** | **5.44** |
| 2 | 50% | 0.935 [0.885–0.968] | 90.0% | 88.1% | 86.4% | 9.40 | 7.40 |
| 2 | 100% | 0.920 [0.830–0.973] | 88.9% | 90.0% | 85.6% | 12.28 | 6.20 |

The tuned two-subject/20% cell has the highest **tuned** mean F1 at that tier. Compared with the *same-tier tuned* 0% cell, F1 improved by **1.8 points**, mean FN fell **2.24**, and mean FP fell **0.76**. But fold-mean F1 differences were **−3.5, +14.2, −5.0, −2.5, +5.6 points** for folds 1–5: two improved and three worsened. Its tuned F1 **88.6%** is also below the two-subject 0%-synthetic **fixed-0.5 F1 of 89.4%**. The exploratory tuned cell cannot be presented as a robust synthetic-data win or chosen as the best dose based on test results.

For transparency, the actual two-subject/20% validation-selected thresholds are:

| Fold | Seed 11 | Seed 22 | Seed 33 | Seed 44 | Seed 55 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.330 | 0.719 | 0.422 | 0.925 | 0.401 |
| 2 | 0.370 | 0.634 | 0.271 | 0.500 | 0.575 |
| 3 | 0.369 | 0.500 | 0.925 | 0.500 | 0.056 |
| 4 | 0.894 | 0.888 | 0.954 | 0.984 | 0.975 |
| 5 | 0.979 | 0.949 | 0.989 | 0.991 | 0.994 |

At two subjects/20%, tuning relative to 0.5 in the *same synthetic cell* raised F1 from **86.8% to 88.6%**, reduced mean FP from **13.92 to 8.84**, and raised FN from **3.60 to 5.44**. Across all 1,375 matched fits, the tuned rule had higher test F1 in 912, lower in 337, and identical F1 in 126. That is a descriptive test comparison, not license to select a rule using the test outcomes. At high additions, tuning commonly trades newly gained recall for fewer alarms; for example ten subjects/50% changes FP **13.12 → 3.28** but FN **1.68 → 7.88**.

## Which real ADLs trigger extra false positives?

At the fixed 0.5 threshold, mean false-positive *trial* counts by activity across five folds and seeds are:

| Training scenario | A02 | A05 | A08 walking | A09 sit/stand | Other four ADLs combined | All real ADLs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Two subjects, 0% | 2.04 | 0.28 | 1.88 | 1.56 | 0.96 | 6.72 |
| Two subjects, 20% | 4.04 | 1.80 | 6.12 | 1.32 | 0.64 | 13.92 |
| Two subjects, 100% | 6.64 | 4.16 | 10.84 | 3.04 | 0.52 | 25.20 |
| Ten subjects, 0% | 0.92 | 0.00 | 1.24 | 0.00 | 0.08 | 2.24 |
| Ten subjects, 100% | 5.36 | 2.40 | 9.32 | 1.08 | 0.12 | 18.28 |

The per-activity test support is fixed across scenarios and averages 12.8 A08 walking and 14.2 A02 trials per fold. These are mean counts, so fractions appear after averaging 25 model evaluations. A08 walking and A02 warrant targeted review, especially when synthetic fall addition increases. `outputs/comparison/PPT_activity_errors.csv` contains activity-level FP and FN means for **every** tier/addition/threshold combination.

## Interpretation, limits, and next controls

The detector training classes were balanced **by window draw**, while the underlying training and real test trial pools were not balanced. Increasing the synthetic-fall pool changed the composition of the fall half of each batch and tended to shift predictions toward falls at threshold 0.5. PR-AUC also declined from **0.963 to 0.934** at the two-subject tier and from **0.988 to 0.975** at the ten-subject tier between 0% and 100%; threshold calibration alone cannot repair the full ranking change.

The same five real held-out test partitions were reused for the whole grid. They establish comparisons **within this dataset**, not independent confirmation of a test-inspected dose. The two/ four-subject selections are one nested subset per fold, not a resampling study. Synthetic samples came from generators trained on the **original ten training subjects**, including some subjects whose real falls and ADLs were withheld from a smaller detector tier. Thus the study does not measure total-pipeline scarcity. S59 has fall but no young ADLs, S31 has young ADLs but no fall; both remain assigned as documented in README.

The next controlled study should (1) resample the two- and four-subject subsets without changing each fold's real test subjects, (2) compare low synthetic additions with **real-fall oversampling at the same fall-draw budget**, and (3) prespecify a validation-only rule for F1 and tolerated ADL false positives before final testing. A separate synthetic-ADL negative challenge may probe model behavior but must not replace real-subject test false-positive estimates. A fresh held-out evaluation is needed to confirm any new dose or threshold selected after inspecting these test results.

## Reusable slide data

- `outputs/comparison/PPT_test_metrics_by_scenario.csv`: all 110 tier × addition × threshold rows; trial metrics, FP/FN counts, fold-mean SD, and tuned threshold quantiles.
- `outputs/comparison/PPT_validation_thresholds_by_run.csv`: exact numeric threshold and test metrics for each of 1,375 tuned runs.
- `outputs/comparison/PPT_paired_fold_deltas.csv`: 550 fold × tier × addition × threshold differences against the same fold/tier 0% baseline, with seeds averaged within fold.
- `outputs/comparison/PPT_activity_errors.csv`: mean test support, FP and FN by activity for all scenarios and threshold rules.

Use the paired fold rows for uncertainty plots; do not treat five seeds as five new subject cohorts. Figures in the original `outputs/comparison/` folder show the full addition curves. All values here are descriptive means over the specified folds and seeds, rounded only for display.
