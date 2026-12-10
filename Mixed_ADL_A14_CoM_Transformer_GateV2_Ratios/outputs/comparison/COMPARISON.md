# Mixed ADL/A10–A14 detector ratio comparison

Completed runs: **175/175**.

All conditions use identical folds, seeds, architecture, optimizer, real-only normalization, and real-only validation/test sets.

| Metric | Best mean condition | Mean |
|:--|:--|--:|
| test_trial_balanced_accuracy | real_only | 0.9652 |
| test_trial_sensitivity | real_only | 0.9642 |
| test_trial_specificity | real_only | 0.9663 |
| test_trial_f1 | real_only | 0.9739 |
| test_trial_auroc | real_only | 0.9829 |
| test_trial_auprc | adl_40real_60syn | 0.9934 |
| false_positive_events_per_adl_minute | real_only | 0.2276 |
| test_A10_sensitivity | adl_40real_60syn | 0.9227 |
| test_A11_sensitivity | real_only | 0.9605 |
| test_A12_sensitivity | real_only | 0.9920 |
| test_A13_sensitivity | real_only | 0.9682 |
| test_A14_sensitivity | real_only | 0.9733 |
| test_A08_TUG_specificity | real_only | 0.9920 |
| test_A08_WALK_specificity | real_only | 0.9048 |
| test_A09_SITSTAND_specificity | real_only | 1.0000 |

Baseline comparisons use five seed-averaged fold pairs per metric with Holm adjustment across six conditions. Five folds have limited power; interpret effect direction and fold consistency alongside p-values.
