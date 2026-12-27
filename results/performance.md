# Worker timing and reproducibility

To understand why the first hosted run was slower, we timed **the same 840 fixtures** on the first Cyberwave worker and on a Mac mini (Apple M4, 10 CPU cores). Start IDs 160–179, all 21 pairings, both sides. Both used MuJoCo 3.16.0 and NumPy 2.3.4. Local results were isolated from the replication dataset.

| Execution | Wall seconds | Rallies/s |
|---|---:|---:|
| One Cyberwave code controller | 155.61 | 5.40 |
| Mac, one worker | 35.03 | 23.98 |
| Mac, seven workers | 8.49 | 98.94 |

The server time comes from the cumulative field of start 179. It excludes deployment and asset loading. The two local runs used the wall time of the entire CLI including startup and CSV writing. This is one timing sample on one controller profile, not a platform throughput limit. A regular code controller processes its assigned fixtures serially. Independent ranges can run at once on different controller instances. Deployment latency matters, especially for small batches.

In a separate Python 3.12 environment, install the following packages and run from the project directory.

```sh
python -m pip install mujoco==3.16.0 numpy==2.3.4
mkdir -p .local
export OPENBLAS_NUM_THREADS=1
time python league.py --start 160 --starts 20 --workers 7 --out .local/mac7.csv
time python league.py --start 160 --starts 20 --workers 1 --out .local/mac1.csv
cmp .local/mac1.csv .local/mac7.csv
```

The two Mac CSVs were byte-identical. The cloud and Mac disagreed on the raw score field for 106/840 rallies. Of 676 rallies without a flag on either machine, 68 had different scores. Individual contact outcomes can diverge between runtimes even with the same version numbers and seeds. The cause was not isolated. This test compares independent rows before the paired exclusion rule, and it says nothing about which player is best. Recompute the published standings from the archived cloud rows for an exact audit.
