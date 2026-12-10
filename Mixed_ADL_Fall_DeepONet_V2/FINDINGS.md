# Mixed ADL and fall DeepONet V2: completed results

**Conclusion.** Calibrating the physics loss and extending training substantially narrowed the fall forecast disadvantage seen in mixed V1. V2 has a small **seven-activity** normalized forecast advantage over its own matched data-only arm, but it does **not** win aggregate A10–A13 held-out fall θ, CoM-x, or normalized MSE. A13 and several ADL channels benefit; A10–A12 remain mixed or worse. The already-inspected held-out subjects make this retrain exploratory for a new generalization claim.

## Scope and integrity

- The attached archive contains 410 real prepared trials (64 walking, 66 sit/stand, 23 older TUG, and 58/64/68/67 for A10/A11/A12/A13), 100 completed runs (five subject folds × five seeds × four weights), 25 validation selections, and 50 held-out evaluations. V1 and V2 prepared manifests have the **same SHA-256** (`3de87e26e8c78ce9d62a332443a88ec0d853a821e2c727e2155ce22b8f095b7b`). The residual equations, seven-activity model, splits, and past-only 0.40 s context are retained; the loss calibration and training budget changed.
- Every four-weight fold/seed group records an identical initial-state digest across its arms. All held-out evaluation records match their fold, seed, mode, and checkpoint digest. The V2 selection remains the subject-activity-balanced **seven-activity validation forecast MSE**, not held-out test error. A zero-weight arm is allowed to win the *overall* validation comparison and is reported separately from the best nonzero physics arm.
- The archive has 10 generated manifests containing **2,702 finite θ/x candidate trajectories**; each uses a training-partition source subject and a validation-selected nonzero-physics checkpoint. All are labeled `ungated`. The archive does not contain the 410 prepared real `.npz` arrays, only their manifest, and it contains no A14 yaw generator.

## Held-out V2 physics versus matched data-only

Lower is better. Each activity entry below averages its held-out trial RMSE within a fold/seed and then gives equal weight to all **25 matched fold/seed pairs**. The fall and ADL rows give equal weight to their constituent activities. Percentage improvement is `(data-only − physics) / data-only`.

| Activity | θ data-only | θ physics | θ improvement | CoM-x data-only | CoM-x physics | x improvement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Older TUG | 28.74° | 28.25° | +1.69% | 62.27 cm | 58.51 cm | +6.05% |
| Walking | 36.58° | 36.16° | +1.15% | 102.40 cm | 103.89 cm | −1.45% |
| Sit/stand | 13.43° | 13.14° | +2.17% | 20.67 cm | 20.12 cm | +2.70% |
| A10 back | 18.71° | 19.00° | −1.57% | 24.21 cm | 24.67 cm | −1.93% |
| A11 front | 19.76° | 20.10° | −1.72% | 29.06 cm | 29.84 cm | −2.69% |
| A12 left | 25.02° | 25.48° | −1.86% | 35.12 cm | 36.26 cm | −3.23% |
| A13 right | 25.03° | 24.75° | +1.11% | 36.42 cm | 36.00 cm | +1.16% |
| **A10–A13 macro** | **22.13°** | **22.33°** | **−0.93%** | **31.20 cm** | **31.69 cm** | **−1.57%** |
| **Three-ADL macro** | **26.25°** | **25.85°** | **+1.52%** | **61.78 cm** | **60.84 cm** | **+1.53%** |
| **Seven-activity macro** | **23.90°** | **23.84°** | **+0.22%** | **44.31 cm** | **44.18 cm** | **+0.28%** |

For the combined normalized score, I reconstructed each trial's forecast normalized MSE from the stored channel RMSEs using the unchanged model scales, θ = 0.4363323 rad and x = 1.0 m: `(θ_RMSE_rad / 0.4363323)^2 + (x_RMSE_m / 1.0)^2`. I averaged trials within subject/activity cells and then fold/seed pairs. This is the held-out analogue of the forecast loss, rather than the arithmetic mean of the channel RMSE columns above.

| Held-out group, all 25 pairs | Data-only normalized MSE | Physics normalized MSE | Physics improvement |
| --- | ---: | ---: | ---: |
| A10–A13 falls | 1.222 | 1.239 | −1.35% |
| Three ADLs | 3.001 | 2.822 | +5.95% |
| All seven activities | 1.877 | 1.821 | +2.96% |

The fall normalized-MSE physics-minus-data difference changes sign across folds: physics is nearly tied in fold 1, worse in folds 2 and 3, and better in folds 4 and 5. Averaged over five seeds, the **data-only minus physics** fall normalized-MSE differences by fold are `+0.001, −0.131, −0.032, +0.068, +0.012`. A descriptive fold-resampling interval for the five-fold mean difference is roughly `−0.078 to +0.034`, including no advantage. Five folds are too few for a strong significance claim.

## Validation selection and the generated subset

The best nonzero physics weight beats its matched zero-weight arm on the seven-activity **validation** score in **22/25** fold/seed groups. Among the 25 best-nonzero selections, λ = 0.0001 occurs 8 times, λ = 0.001 occurs 6 times, and λ = 0.01 occurs 11 times. The overall validation winner is λ = 0 in fold/seed **4/5, 5/1, and 5/3**. The checkpoint selected for generation in fold 5/seed 1 is therefore a nonzero-physics candidate even though its matched zero-weight arm has a better overall validation score. Generation eligibility is not evidence of physics superiority.

| Fold | Top two validation-ranked nonzero-physics seeds | Candidate trajectories |
| ---: | --- | ---: |
| 1 | 4, 1 | 526 |
| 2 | 5, 3 | 550 |
| 3 | 2, 5 | 556 |
| 4 | 4, 3 | 550 |
| 5 | 2, 1 | 520 |
| **Total** | **10 seeds** | **2,702** |

Across the **ten generated-seed pairs**, fall θ is 22.31° with physics versus 22.18° data-only; fall x is 32.13 cm versus 32.09 cm. Reconstructed fall normalized MSE is 1.275 versus 1.273. The all-seven normalized score is 1.530 versus 1.600, a **4.35% improvement** driven mainly by ADL behavior. Selecting the two best physics seeds changes the sample of held-out comparisons; it does not change the fall conclusion.

## What changed relative to mixed V1

V1 and V2 use identical prepared trial manifests and the same subject folds, so the following is a useful **descriptive** comparison. Both physics and zero-weight arms were retrained; V2's weight selection may choose a different λ and different top seeds. No single change is isolated as a causal explanation.

| A10–A13 held-out macro, all 25 pairs | V1 data-only | V1 physics | V2 data-only | V2 physics |
| --- | ---: | ---: | ---: | ---: |
| θ RMSE | 22.19° | 22.75° | 22.13° | 22.33° |
| CoM-x RMSE | 30.60 cm | 32.37 cm | 31.20 cm | 31.69 cm |
| Reconstructed normalized MSE, subject/activity balanced | 1.142 | 1.229 | 1.222 | 1.239 |

Thus V2's **physics fall θ and x errors are lower than V1's physics errors**, and its paired θ/x deficit shrinks (roughly 2.50%/5.81% worse than data-only in V1 to 0.93%/1.57% worse in V2). But V2 physics does not beat V2 data-only on falls; V2's fall normalized MSE is slightly **higher** than V1 physics in absolute terms (1.239 versus 1.229), because the normalized calculation emphasizes squared errors. Across all seven activities, V1's physics normalized MSE was 1.482 versus V2's 1.821 across all 25 pairs, so V2 does not improve that absolute pooled score either. Do not state that V2 physics wins all falls or universally improves every metric.

The calibration likely prevents raw residuals from dominating: among 450 periodic training diagnostics from the selected physics arms, the **median weighted physics/data gradient-norm ratio is about 0.005** (largest observed about 0.167). These sparse, first-batch diagnostics describe training influence; they do not prove that the cartpole equation fits each ADL or establish why the test errors changed. The seven-activity validation objective can favor ADL gains while A10–A12 regress.

## Quality and next decision

All 2,702 generated files are structurally valid, finite, and sourced from training subjects, but **none has passed the V2 activity-by-fold quality GATE**. Apply the same complete-pass rule independently by activity/fold: all four boundary metrics, normalized RMSE **and** normalized DTW, and at least five of six kinematic metrics. Review moving-support ADLs and any A14 yaw separately. Do not silently substitute these V2 candidates for earlier gated V1 samples.

For a research claim, report both the small seven-activity benefit and the remaining fall deficit. If the goal is a fall-specific physics advantage, test a *prespecified* fall-focused validation criterion on an untouched evaluation set; avoid tuning to the already-inspected V1/V2 held-out subjects. Downstream fall-detector augmentation is a distinct experiment and must use real-only validation/test subjects and only candidates that pass the relevant gate.
