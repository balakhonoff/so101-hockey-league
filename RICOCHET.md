# Ricochet | Independent evaluation protocol

Frozen before the first evaluation on IDs 700000 through 701999. The local MuJoCo scene, time limit, action limits, referee and seven scripts are unchanged. The agent is the frozen Attack network with an observation-only lateral planner and wide return cover. Development included the previous tests, moving starts in 300000–300624 and a prototype screen on 310000–310699. The final version uses the measured angle for a missing older command during startup.

## Success criterion

Use all 2,000 new starts per rival with the original mix of serves. Play each twice with seats swapped. Test the seven league scripts plus both previous frozen neural policies (Pilot and Attack), for 36,000 rallies. No interim tests, early stopping, replacements or additional starts. Publish the entire schedule regardless of outcome.

A flagged exit, lift or physics issue removes both legs of that matchup for that start. Keep fast pucks in the primary evaluation. Count wins, losses and draws from Ricochet's perspective. For each rival, sum scores within each pair, omit zero sums from the exact two-sided sign test and apply Holm adjustment to the nine p-values. Success requires more wins than losses, more positive than negative pairs and adjusted p below 0.05 **for each rival**. This accounts for shared starts between seats and controls the family-wise error rate across opponents.

Report two descriptive checks. First, count an invalid leg as a draw while retaining its counterpart. Second, exclude pairs where either leg has a sampled peak puck speed above 3 m/s. Neither check changes the primary result.

## Reproduction

Use Python 3.12 with requirements.txt and a C++17 compiler. From the project root use a fresh destination.

```sh
mkdir -p .local
clang++ -std=c++17 -O3 -shared -fPIC intercept.cpp -o .local/intercept.so
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest test_ricochet
python ricochet_eval.py .local/ricochet-test --workers 8
python duel_report.py .local/ricochet-test/test.csv
```
