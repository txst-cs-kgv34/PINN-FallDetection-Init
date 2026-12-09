# Mixed ADL and fall DeepONet V2: rationale and planned comparison

**Status: code prepared, V2 has not been trained. No V2 test result or physics advantage is claimed.**

## Previous evidence

The A10–A13-only activity-specific V2 experiment reported 2.76% lower normalized held-out forecast MSE, 0.88% lower θ RMSE, and 0.97% lower CoM-x RMSE for its validation-selected arms against matched zero-weight runs; its intervals included zero, and 9/25 selections used zero physics weight. The benefit was modest and activity-dependent.

In the corrected mixed experiment, averaging A10–A13 across all 25 fold/seed comparisons gave θ RMSE 22.72° with validation-selected nonzero physics versus 22.20° without physics (2.3% worse), and x RMSE 32.33 cm versus 30.61 cm (5.6% worse). The ten top-two-seed comparisons similarly favored data-only on aggregate falls. TUG improved with physics; including ADLs can conceal fall-specific regressions in a seven-activity average.

The mixed experiment changed several factors besides the activity set. Its physics loss used unscaled residuals pooled over valid frames at full strength from epoch one, with 150 epochs maximum and patience 30. The A10–A13 V2 experiment used separately scaled residuals, equal averaging by present activity head, a 100-epoch physics ramp, 800 epochs maximum, and patience 100. The mixed ADL clips contain about 65% of all prepared valid frames and are longer than falls, making frame-pooled physics particularly sensitive to ADLs. Different horizons and x normalization prevent attributing the regression solely to adding ADLs. The recorded mixed histories cannot demonstrate that physics gradients dominated optimization, because that diagnostic was not logged.

## Predeclared V2 study

Keep the mixed seven-activity data, folds, architecture, 15 s horizon, x normalization, residual equations, and past-only context. Restore the A10–A13 V2 physics *calibration* and training budget for all four matched arms: λ = 0, 0.0001, 0.001, 0.01. Preserve the mixed seven-activity subject-activity-balanced validation score as the checkpoint and weight-selection criterion. Record fall-only and ADL-only validation measures as diagnostics. Save the best nonzero physics arm and the overall best arm separately to reveal cases where λ = 0 wins.

Primary analysis after training: compare matched nonzero physics and zero-weight arms on held-out A10–A13 θ and x forecast errors, aggregated by fold/seed and activity; report ADLs separately. Also report the count of validation groups where the overall selected weight is zero, residual diagnostics, and per-activity behavior. Selection, including top two physics seeds per fold for **candidate synthetic generation**, must be based on validation only. Apply the agreed activity-by-fold quality GATE independently afterward. The observed held-out subjects were used to formulate this retrain; treat its gains or losses as exploratory. A confirmatory advantage requires new untouched subjects or another prespecified outer evaluation.
