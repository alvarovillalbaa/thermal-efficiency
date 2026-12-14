# Hard spacing between additional radiant requests

A minimum **13 hours** between additional radiant requests is feasible
across all four NIST test calendars with the frozen baseline requests left
in place. **14 hours** is already infeasible in Year 2, alignment 1.
This is the exact common maximum on the integer-hour grid. The comparison
keeps the 10 mK MAE and 20 mK p95 limits above the hourly-radiant forecast
for both rooms. [Frozen timing comparison](../../../../successors/nist-room-radiant-spacing-v1/README.md)

| Year and UTC alignment | Largest allowable minimum spacing | Extras in the witness at the feasible endpoint | 20 h | 48 h |
| --- | ---: | ---: | --- | --- |
| Year 1, 0 | No additions needed | 0 | Feasible | Feasible |
| Year 1, 1 | 128 h | 23 | Feasible | Feasible |
| Year 2, 0 | 17–19 h | 151 at 17 h | Excluded | Excluded |
| Year 2, 1 | 13 h | 188 | Excluded | Excluded |

In Year 2, alignment 1, at least 52 living-room errors have to move
below the allowed p95 threshold, net of any new exceedances. At a 14 h
separation the maximum possible net reduction is 50. This excludes
every schedule under that spacing, even with hindsight. At 20 h,
alignment 0 requires a combined certificate using both rooms' MAE
budgets and the living-room p95 budget. The 18 h and 19 h cases in that
alignment remain unresolved. [Exact schedules and exclusions](../../../../successors/nist-room-radiant-spacing-v1/results/study.json)

The earlier chronological trigger accumulated one extra request for each
ten two-hour blocks. A hard 20 h separation prevents that allowance from
being spent in a cluster. Both Year 2 alignments are excluded under the
hard constraint. The feasible schedules use already observed errors and
the spacing applies only between the extra requests. Counts in the table
describe feasible witnesses. The comparison concerns one instrumented
house, with actual polling latency and prospective forecast performance
still untested.
[Prior cumulative allowance](nist-room-radiant-topup-findings.md) ·
[Verification](nist-room-radiant-spacing-verification.json) ·
[NIST archive](https://pages.nist.gov/netzero/data.html)
