# Independent replication

Freeze the v1.0.0 physics, all seven policies, three-second horizon, randomization, scoring, paired exclusions and alternative scoring. Use 800 fresh start IDs 160–959 (160 resting, 640 moving), each in both assignments across 21 pairs. This gives 33,600 rallies, independent of the 160 original starts. Do not stop early, retune or pool with the pilot to claim significance. Primary comparisons are two-sided exact sign tests over non-tied paired starts, Holm family-wise correction across all 21 at 0.05. Report the full table regardless of outcome. Ranking by mean points is descriptive.

```sh
python league.py --start 160 --starts 800 --out new.csv
python report.py new.csv --start 160 --starts 800
```
