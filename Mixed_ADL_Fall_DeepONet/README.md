# Mixed fall/ADL planar DeepONet experiment

This folder prepares the existing A10–A13 fall records, the existing A14 rotation
records projected to theta and CoM-x, and three real non-fall activities for a
single eight-condition planar DeepONet. It imports the existing
`operator_core.py`: the delayed CartPole residual equations and controller
force function are unchanged. Eight activity heads share one context encoder,
branch, trunk and trajectory output.

**Scope:** outputs are conditional theta/CoM-x trajectories. They retain the
first 0.40 s of the real source and forecast the remainder. They are not full
32-joint skeletons, and A14 yaw is not generated in this planar experiment.
The established A14 yaw generator remains a separate experiment.

## Inputs and trial decisions

- Use the existing sibling physics experiment folders with their committed
  `outputs/real_data_full/{planar,rotation}` prepared arrays and manifests.
  The existing `S*_PINN_audit` folders must contain the A14 raw skeletons
  for future-free planar reprojection.
- Put `ADLSamples/` at repository root. `prepare.py` also accepts `--adl-zip`
  to read the supplied archive without extracting it.
- Use the root `human_subjects_demographics.csv`.
- Each source CSV contains 32 Kinect joints × 3 coordinates in millimetres,
  at **30 fps**; prepared trajectories use the existing **100 Hz** grid.
- Exclude S23A08T01–03 (TUG tracking jumps), S45A09T01 (tracking switches),
  S49A09T01 and S49A09T04 (incomplete sit/stand motion). Review the exclusion
  list in `config.json` if the underlying files are corrected later.
- The initial five frames establish ADL anatomical forward and lateral axes
  using the source skeleton and the camera vertical. This differs from fall
  preparation's initial standing frame; the definition and its cross-activity
  effect require explicit evaluation. A14 is reprojected onto the initial
  anatomical forward axis: its old prepared axis used future onset-to-contact
  displacement. No future trajectory defines the new A14 axis.

Expected prepared counts: A08 walking 64, A09 sit/stand 66, A08 older TUG 23,
A10 58, A11 64, A12 68, A13 67, A14 49; **459 total**.
No gate approval is implied by successful preparation.

## Training and generation

Install the existing physics experiment's requirements, including PyTorch,
NumPy and SciPy. From this folder:

```bash
python prepare.py
python train.py --fold 1 --mode physics --device cuda
python train.py --fold 1 --mode data_only --device cuda
python evaluate.py --fold 1 --device cuda
python evaluate.py --fold 1 --mode data_only --device cuda
python generate.py --fold 1 --device cuda
```

Repeat the train and generate commands for folds 2–5. The data-only arm is a
scientific control; generation currently uses the physics arm. `--epochs 1`
allows a diagnostic smoke run, marked incomplete in `selection.json`. It
cannot be used as a finished generator unless `generate.py` receives
`--allow-diagnostic-checkpoint`, which leaves the output marked incomplete.
The default training schedule in `config.json` is a first 150-epoch pilot,
with validation-only early stopping; it has not been tuned on test subjects.

Subjects are split before training or generation. The original five young
subject test folds are retained; one older subject is test and another
validation in each fold. S31 and S59 stay in the same partition, as in the
existing dataset review. Real ADL and fall subject IDs remain distinct in
metadata. Generated candidates come **only from training subjects** and
remain in that source subject's partition. Validation chooses the checkpoint;
held-out test subjects are reserved for the final forecast evaluation.

The model time horizon increases to 15 s so complete walking and TUG trials
fit. The CoM-x normalization scale increases from 0.25 to 1.0 m to account
for longer forward travel; these are model/data changes, **not changes to the
CartPole equation**. The model still uses the 0.40 s context and the existing
fixed delayed CartPole constants. For ADLs the foot pivot is fixed at the
initial foot midpoint; its appropriateness for seated phases and walking
must be checked against real trajectories.

`prepared/manifest.json` records source lineage, exclusions and counts.
`runs/fold_*/physics/` contains checkpoint, validation history, split and
data hash; `runs/fold_*/data_only/` is the matched control. Evaluation
saves real held-out trial metrics separately by activity. Each
`generated/fold_*/candidate_manifest.json` marks every output as **ungated**.
Generation applies the established C1 decaying boundary correction. Do not
feed these candidates to the detector before independent quality checks.

## Next: fall and non-fall quality GATE

Fit thresholds on real **training subjects only**, separately for all eight
labels. Verify finite time series, boundary continuity, duration, trajectory
shape, velocity/acceleration, direction and turnaround or chair-transition
completion as appropriate. Check both angular and horizontal CartPole
residuals by label; high real ADL residuals may signal model mismatch rather
than bad generation. Compare generators with and without physics on held-out
real subjects before claiming an advantage. Keep only accepted candidates in
an approved-only manifest and preserve source-subject provenance.
