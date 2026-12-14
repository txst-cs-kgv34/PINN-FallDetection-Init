# Package validation

- Seven automated tests cover nested subjects, stable real ADLs and evaluation sets, unique/nested synthetic doses, identical synthetic pools across scarcity tiers, invalid split rejection, forbidden source rejection, pool shortage rejection, and CPU training/evaluation/checkpoint reuse with mismatch detection. Comparison tests verify complete-grid reporting and missing-run rejection.
- All 225 scenario manifests were constructed against the reviewed 459-real/2,447-synthetic metadata. No requested dose exceeds its permitted unique candidate pool.
- Python syntax compilation and Bash syntax validation passed.
- CPU model smoke testing uses generated fixtures, not scientific study results. Full source trajectory arrays are not included in the reviewed detector results ZIP, so the delivered `prepare` command performs the full array audit on Sun before training. No CUDA training or full experimental run was performed here.
- Run counts: 5 outer folds × 5 real-subject tiers × 9 doses × 5 initialization seeds = 1,125. One nested subset ordering per fold; no hidden extra subset repetitions.
