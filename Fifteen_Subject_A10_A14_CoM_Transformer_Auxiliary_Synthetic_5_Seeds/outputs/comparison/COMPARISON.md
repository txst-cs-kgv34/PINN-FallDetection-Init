# Auxiliary synthetic experiment: development diagnostic

Completed 30 runs; paired initialization, real-example order, fixed update counts, real exposure, scalers, and evaluation sample identities match.

Primary: final fixed-budget checkpoint. Secondary best-validation checkpoint is selected at different exposure and must not replace the primary endpoint.

Existing generator folds overlap detector-held-out subjects. These validation comparisons are optimization diagnostics, not an unbiased model-selection or generalization claim. No test predictions are generated.

| Condition | Validation BA | Sensitivity | Specificity | FP events / ADL min |
|:--|--:|--:|--:|--:|
| alpha_000 | 97.40% | 96.27% | 98.52% | 0.109 |
| alpha_010 | 94.91% | 93.75% | 96.08% | 0.257 |
| alpha_025 | 94.82% | 93.40% | 96.24% | 0.249 |
