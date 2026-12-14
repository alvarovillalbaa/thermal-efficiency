# How far apart can additional radiant readings be?

Keep the frozen [NIST forecast tree and extra-read study](../nist-room-radiant-topup-v1/README.md).
The new constraint sets a minimum elapsed UTC-hour separation between
consecutive additional requests. The original requests remain in place.
The comparison uses one-hour forecast MAE and nearest-rank p95 in the two
rooms, with the original 10 and 20 mK margins against hourly readings.
All four year and alignment calendars remain in scope.

Each added request changes four integer costs at its own issue. For any
nonnegative weighting of these gains, the sorted issues form a weighted
interval scheduling problem. At each issue, either skip it or take its
weighted gain plus the best schedule ending early enough. If the largest
weighted gain falls below the weighted deficit, all schedules at that
spacing are excluded. A specific schedule that meets all four original
budgets certifies feasibility.

Test 20 h and 48 h separately. Search the integer spacing between a
feasible schedule and an exclusion. The enclosing interval remains open
if the configured probes cannot close it. Additional requests outside the
scored intervals cannot improve the frozen error budgets. If the original
schedule already passes, the empty set of additions satisfies every
spacing. A gap restricts additional requests relative to one another.
The retained baseline can still read within a gap.

The audit rebuilds the integer budgets, checks witnesses using the
underlying errors and recomputes excluded maxima in reverse time.
Selected times use realized errors. This comparison measures archived
schedule feasibility under a timing constraint.
[NIST data](https://pages.nist.gov/netzero/data.html)

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_spacing.py seal
python3.12 -B run_spacing.py capture --freeze-sha256 FREEZE
python3.11 -B run_spacing.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_spacing.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
