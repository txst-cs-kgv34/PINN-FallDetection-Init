# Mixed ADL/A14 complete-pass GATE V2: pending execution

**Status:** runnable source package prepared; **no V2 GATE pass counts are claimed yet**. Run `bash run.sh gate` with the new mixed V2 result archive, its matching 410 prepared real arrays, and the corrected separate A14 result archive. Then share `Mixed_ADL_A14_CompletePass_Gate_V2_Results.zip` for an activity/fold review.

## Fixed protocol and scope

- Eight conditions: younger walking, older TUG, sit/stand, A10 back, A11 front, A12 left, A13 right from the new mixed V2 generator; A14 rotate from its separate existing generator.
- Expected candidates: **2,702 mixed V2 + 340 A14 = 3,042**, two validation-selected nonzero-physics seeds per fold from each generator. A14's own seed selection is independent of mixed V2's.
- Per activity/fold, the prior `train_only_complete_pass_v1` calibration and thresholds are used unchanged: **all 4** θ/x boundary checks, **both** normalized RMSE and normalized DTW, and **at least 5 of 6** kinematic checks. A14 yaw participates in shape/kinematics and can trigger two additional review holds before detector eligibility.
- The mixed V2 prepared manifest SHA-256 matches the old mixed V1 manifest (`3de87e26e8c78ce9d62a332443a88ec0d853a821e2c727e2155ce22b8f095b7b`). Consequently, the new code explicitly checks the mixed **V2 training-protocol marker** and the selected checkpoint digests and subject partitions. Matching trial IDs alone cannot distinguish V1 and V2 candidates.
- A read-only preflight against the supplied mixed V2 results and the previously reviewed A14 results archive verified the same source-manifest digest and **exactly matching frozen train/validation/test subject partitions in all five folds**. The A14 archive has the expected 340 generated candidates. The full signal-level GATE cannot run here because the mixed generator results package does not include its 410 real prepared `.npz` arrays; those remain in the V2 folder on Sun.

## Results to record after the Sun run

`gate_results/pass_summary.csv` reports candidate, complete-pass, and detector-eligible counts independently for each of 40 fold/activity cells. `candidate_gate.jsonl` records all 12 metric values and per-metric decisions for every candidate, plus A14 yaw holds and source integrity errors. `calibration.json` records the train-only limits, channel scales, real-array hashes, and generator archive hashes. No old V1 GATE pass rates should be carried forward: the V2 trajectories and top-two seed indices differ.

The previous mixed V1 + A14 gate reported **2,632/3,042 complete passes** and **2,501/3,042 detector-eligible** after A14 yaw holds. Those are historical comparison figures, **not V2 outcomes**. A direct comparison will require per-activity/fold counts using the same thresholds and source data, including TUG and A14 holds. Any detector preparation remains unapproved until the quality review and downstream real-only validation/test protocol are accepted.
