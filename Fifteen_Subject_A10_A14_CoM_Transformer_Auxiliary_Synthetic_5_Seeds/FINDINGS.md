# Findings

Pilot results pending. This package implements the real-exposure-preserving diagnostic proposed after the completed replacement-ratio experiment.

The original overall result favored real-only training. This diagnostic does not assume that synthetic data will help. It changes real-data exposure, synthetic loss contribution, and schedule explicitly; it cannot attribute a difference from the OLD experiment to only one of those changes. Its internal three-arm comparison varies alpha under the same new protocol.

A generator-fold audit identified overlap with detector-held-out subjects in the reused synthetic data. Treat the outputs as development diagnostics only. Do not report a clean held-out generalization benefit from this protocol. Strict evaluation requires aligned generator/selection/quality-gate splits.

Inspect final-checkpoint validation balanced accuracy, sensitivity, specificity, false-positive event rate, activity patterns, component losses and run-to-run consistency. Best-checkpoint metrics are secondary because checkpoint selection changes exposure. The unchanged detector uses theta/x only.
