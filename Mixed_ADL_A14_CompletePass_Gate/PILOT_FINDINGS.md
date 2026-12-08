# Local GATE dry run on the supplied corrected result archives

This is a **provisional protocol demonstration**, not a claim that candidates passed an earlier, unspecified GATE. The mixed archive had 2,702 top-two physics candidates and the A14 archive had 340. For the local check, the available mixed real preparation contained the same 410 trial IDs, source hashes and valid lengths as the Sun manifest; all 2,702 generated observed prefixes and valid lengths matched those local arrays. A14's 49 real arrays came from its results archive.

| Activity | Candidates | 4+2+6 complete pass | Detector eligible after A14 yaw review holds |
| :-- | --: | --: | --: |
| Older TUG | 138 | 61 | 61 |
| Younger walking | 432 | 345 | 345 |
| Sit/stand | 432 | 362 | 362 |
| A10 | 380 | 332 | 332 |
| A11 | 422 | 389 | 389 |
| A12 | 450 | 426 | 426 |
| A13 | 448 | 408 | 408 |
| A14 | 340 | 309 | 178 |
| **Total** | **3,042** | **2,632** | **2,501** |

For A14, 78 candidate copies have a source yaw step over 30° and 88 have an opposite yaw direction; 18 have both flags. These flags are **review holds**, not failures of the requested 4+2+6 expression. The high raw A14 complete-pass count despite previously observed large yaw error is a reason to review the train-only empirical shape limits and yaw trajectories before approving the protocol; percentile calibration alone does not prove biomechanical plausibility.

With one synthetic variant per accepted real source trial and a uniform ratio in every fold/activity, **0, 0.05, 0.10 and 0.15** are feasible across all five folds. Ratio 0.15 adds 228 synthetic training examples across five fold manifests (154 fall, 74 non-fall), while all validation/test examples remain real. **0.25 uniform is unavailable** because fold 2 TUG has only two eligible source trials for a target of three. Fall-only **0.25** is feasible (257 synthetic fall training entries across five folds); 0.5 and 1.0 are not. ADL-only can reach 0.15 uniformly across its three activities. Ratios describe *per-fold training placement*; repeated real training entries across different folds are not independent people or trials.

Re-run the GATE and preparation on Sun using the exact result packages and prepared arrays from that experiment. Freeze the metric definitions and thresholds before comparing detector conditions, and retain the source review flags and complete per-candidate records for audit.
