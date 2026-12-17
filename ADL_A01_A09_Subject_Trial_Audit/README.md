# A01–A09 young-subject ADL audit

Run this audit before preparing the class-balanced joint-subject-scarcity detector. It reads raw 32-joint skeleton CSVs from `ADLSamples/S*_ADLSamples/`, including young-subject A08 walking. It ignores `S*_TUGSamples/` and macOS metadata. The audit does not train a model or change the existing scarcity experiment.

## Run beside the existing experiment

Place this folder inside `PINN-FallDetection-Init`, beside `ADLSamples` and `CoM_Transformer_FallScarcity_FrozenDeepONet`. The only Python dependency is NumPy.

```bash
source "$HOME/.venv/bin/activate"
cd ~/PINN-FallDetection-Init/ADL_A01_A09_Subject_Trial_Audit
python audit.py
```

For an archive rather than an extracted directory:

```bash
python audit.py --adl-zip ../ADLSamples.zip
```

The script automatically reads `../CoM_Transformer_FallScarcity_FrozenDeepONet/prepared/plans.json` when present. Pass `--plans /path/to/plans.json` if it lives elsewhere. Without that file, the global and per-subject reports still run, but `fold_tier_counts.csv` is not written. Use `--output /path/to/output` to change the output location.

## Reports

- `audit_results/trial_audit.csv`: one row per named young ADL CSV, exact trial ID, file hash, frames, assumed duration, structural status, and review flags.
- `audit_results/subject_activity_counts.csv`: usable trial counts for each subject × A01–A09.
- `audit_results/subject_activity_detail.csv`: present and usable trial IDs and absent T01–T05 IDs. Missing IDs are observations, not proof that a trial was expected.
- `audit_results/fold_tier_counts.csv`: usable young ADLs from the **same fall subjects selected** in each existing fold and 10/8/6/4/2 tier, by activity. It uses the zero-synthetic plans solely to obtain the nested subject sets; no synthetic samples are audited.
- `audit_results/summary.json`: status totals, missing activities and mismatched fall/ADL subject IDs.

The skeleton parser expects 96 numeric columns (32 joints × xyz) and at least five frames. Durations assume the confirmed 30 fps; raw CSVs do not contain timestamps. `usable` means structurally readable, finite data with at least five frames. It does **not** certify correct activity execution, reliable tracking, CoM preparation, or motion plausibility. A pelvis displacement above 0.5 m between frames and an all-zero frame are **review flags**, not automatic exclusions. The three young A09 trials excluded by the earlier mixed experiment retain `previously_excluded` status. Manually review all flagged trials before V2 preparation.

## Results on the available December 4 ADLSamples(1).zip snapshot

The archive has **549 young-subject CSVs**, of which **540 are structurally usable** under these rules. Five files fail numeric parsing, one is empty, and three are prior A09 exclusions. There are 26 older TUG CSVs in the archive; the audit intentionally ignores them.

| Activity | Usable young trials |
|---|---:|
| A01 | 69 |
| A02 | 71 |
| A03 | 65 |
| A04 | **0; no A04 file in this snapshot** |
| A05 | 70 |
| A06 | 66 |
| A07 | 69 |
| A08 walking | 64 |
| A09 sit/stand | 66 |

Across the five existing folds, the selected ten fall subjects contribute **315–370** usable ADL trials; the selected two subjects contribute **64–80**. Each existing two-subject selection has at least one usable trial in every *available* young ADL activity (A01–A03 and A05–A09). Every fold and tier lacks A04 because it is absent globally. **S59 belongs to the fall cohort but has no young ADL folder; S31 has young ADLs but no falls in that cohort.** Therefore, selecting the same fall subjects for both classes does not produce equal subject or trial counts. The planned class-balanced draw rule must be specified separately.

Do not describe a V2 run as A01–A09 complete unless A04 data are provided and audited. If this is the complete ADL collection, decide explicitly whether V2 covers the eight available ADLs or whether A04 can be recovered. Re-run this audit on the actual Sun repository copy before freezing V2 counts and exclusions.
