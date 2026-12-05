# Mixed fall/ADL planar DeepONet experiment

This folder prepares the existing A10–A13 planar fall records and three real
non-fall activities for a single seven-condition planar DeepONet. The existing
A14 rotation DeepONet remains separate because its yaw channel cannot be
represented faithfully by a planar theta/CoM-x forecast. It imports the existing
`operator_core.py`: the delayed CartPole residual equations and controller
force function are unchanged. Seven activity heads share one context encoder,
branch, trunk and trajectory output.

**Scope:** outputs are conditional theta/CoM-x trajectories. They retain the
first 0.40 s of the real source and forecast the remainder. They are not full
32-joint skeletons. A14 generation must use its separate rotation model and
matched subject splits before its samples can be combined for detector training.

## Inputs and trial decisions

- Use the existing A10–A13 physics experiment's committed
  `outputs/real_data_full/planar` prepared arrays and manifest.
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
  effect require explicit evaluation. No future trajectory defines the ADL axis.

Expected prepared counts: A08 walking 64, A09 sit/stand 66, A08 older TUG 23,
A10 58, A11 64, A12 68, A13 67; **410 total**.
No gate approval is implied by successful preparation.

## Training and generation

Install the existing physics experiment's requirements, including PyTorch,
NumPy and SciPy. From this folder:

```bash
python prepare.py
for weight in 0 0.0001 0.001 0.01; do
  python train.py --fold 1 --seed-index 1 --physics-weight "$weight" --device cuda
done
python select.py --fold 1 --seed-index 1
python evaluate.py --fold 1 --seed-index 1 --device cuda
python evaluate.py --fold 1 --seed-index 1 --mode data_only --device cuda
python generate.py --fold 1 --seed-index 1 --device cuda
```

Seed-wise run of all folds:

```bash
bash run_remaining.sh train 1 2 3 4 5
bash run_remaining.sh evaluate 1 2 3 4 5
bash run_remaining.sh generate 1 2 3 4 5
bash run_remaining.sh package
```

Start with seed index 1 as a pilot. After reviewing its validation scores,
repeat the matched four-arm comparison for folds 1–5 and seed indices 1–5.
The data-only arm is the lambda=0 control. For each fold and seed, the
nonzero physics weight is selected using validation subjects only; there
is no previously chosen universal best weight. All four arms in a fold and
seed start from the same random initialization and use the same sampling
seed. No random initialization is cherry-picked. `--epochs 1`
allows a diagnostic smoke run, marked incomplete in `selection.json`. It
cannot be used as a finished generator unless `generate.py` receives
`--allow-diagnostic-checkpoint`, which leaves the output marked incomplete.
The default training schedule in `config.json` is an initial 150-epoch budget,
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
`runs/fold_*/seed_*/lambda_*/` contains checkpoints, validation history,
split and data hash; `selected_physics.json` records the validation choice.
The lambda=0 arm is the matched control. Evaluation
saves real held-out trial metrics separately by activity. Each
`generated/fold_*/seed_*/candidate_manifest.json` marks every output as **ungated**.
Generation applies the established C1 decaying boundary correction. Do not
feed these candidates to the detector before independent quality checks.

## Share the results for review

After running any completed fold/seed arm, run:

```bash
python package.py
```

This creates `Mixed_ADL_Fall_DeepONet_Results.zip` beside the scripts. Upload
that ZIP for findings. It includes all available run files (including model
checkpoints, histories, selected weights and held-out metrics), generated
candidate trajectories and manifests, any future `quality/` outputs, source
scripts, the representative plot, and the prepared source manifest. The
archive records completed versus diagnostic runs and how many fold/seed
selections, evaluations, and generation manifests are present. You can share
a one-seed pilot before completing all five seeds; its manifest will show the
partial coverage. It excludes the original ADL skeleton CSVs and prepared
input arrays, which already live in your repository. For a different output
location, pass `--output /path/to/results.zip`.

## Next: fall and non-fall quality GATE

Fit thresholds on real **training subjects only**, separately for all seven
labels. Verify finite time series, boundary continuity, duration, trajectory
shape, velocity/acceleration, direction and turnaround or chair-transition
completion as appropriate. Check both angular and horizontal CartPole
residuals by label; high real ADL residuals may signal model mismatch rather
than bad generation. Compare generators with and without physics on held-out
real subjects before claiming an advantage. Keep only accepted candidates in
an approved-only manifest and preserve source-subject provenance.
