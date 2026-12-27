# Cyberwave replication · 27 December 2026

**PlannerPro had the best win–loss difference (+405), followed by Punch (+353) and Sniper (+340).** PlannerPro finished ahead of each opponent, including a 42–25 record against Punch with 1,209 draws. After correcting for all 21 matchups, the experiment still cannot identify a unique winner among the top five. Each of the five beats both Follower and Static under the planned tests. Follower also beats Static.

[Standings](replication.md#wins-minus-losses) · [Head-to-head table](replication.md#head-to-head) · [All 21 tests](replication.md#all-matchups) · [Raw worker rows](cloud.log) · [CSV](replication.csv) · [Session manifest](workers.json) · [Audit instructions](../cloud/README.md#how-to-audit-this-run)

| Experiment | Local v1 shown in the film | Cyberwave v2 |
|---|---:|---:|
| MuJoCo / NumPy | 3.3.0 / 2.2.6 | 3.16.0 / 2.3.4 |
| Distinct start IDs | 0–159 | 160–959 |
| Scheduled rallies | 6,720 | 33,600 |
| Scored after paired exclusions | 5,584 | 27,530 |
| Pairs excluded | 568 of 3,360 | 3,035 of 16,800 |
| Leader by mean points | Punch | PlannerPro |
| Leader if flagged legs count as draws | PlannerPro | PlannerPro |

The summary shows total wins minus losses. The [original scoring rule](replication.md#scoring-used-in-the-original-protocol) weights each opponent equally and gives the same order for v2. The fivefold replication used the [frozen protocol](protocol.md). Both arms and the puck were stepped inside Cyberwave's hosted Python code controllers, in simulation mode. The local machine collected rows and computed the report. Neither the original tournament nor the Mac timing check contributed scores. The model and policy snapshots are unchanged. The server runtime differs from v1, so differences between the two leaderboards cannot be attributed solely to sample size.

## Why five times as many games still leave uncertainty

Each start gives the same matchup two attempts with reversed sides. For PlannerPro vs Punch, 162 starts lost at least one leg to a physics check. The 638 remaining starts produced 584 tied pairs. Only **54** pairs separated the two policies, 35 for PlannerPro and 19 for Punch. Their two-sided exact sign test gives p = 0.04022 before correction. Across the prespecified family of 21 comparisons, Holm-adjusted p = 0.4022. This is insufficient evidence at the 0.05 threshold. It also does not establish equivalence.

The team with the largest mean can change with a few decisive starts. PlannerPro led Punch by about 0.34 percentage points in the primary ranking. Counting individual flagged legs as draws reduces the gap to about 0.04 points. A future trial could name **only** PlannerPro vs Punch as its primary comparison before collecting new starts. Reusing this result as a single preselected test would misrepresent the experiment.

## Scope

18.1% of paired starts were removed. A lifted bat or an off-goal exit invalidates both legs. Physical grip loss, camera errors, people and friction drift are outside this benchmark. The live footage is Punch on the development rig. The standings report simulated play and provide no evidence of a physical win rate.

## Timing

Between the first controller session creation at 18:47:31 UTC and the last simulation stop at 19:53:23 UTC, wall time was about **66 minutes**. That includes the serial start, deployment and rebalancing. The two working queues finished eight seconds apart. The sum of individual worker compute intervals is 6,633.05 s. This is a measure of overlapping work, not a controlled serial-vs-parallel trial. See [performance measurements](performance.md).
