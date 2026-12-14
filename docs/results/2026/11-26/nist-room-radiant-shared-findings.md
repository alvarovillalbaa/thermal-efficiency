# One shared radiant request under both rooms' error limits

With the realized errors available, one common request per two-hour
block meets both rooms' one-hour forecast limits in all four
year and UTC alignment combinations. The retained calendars
also meet **75% of the allowed increases**, which is 7.5 mK in
mean absolute error and 15 mK at the 95th percentile. At half
the allowances, both second-year calendars are infeasible.

| Allowed increases in MAE / p95 (mK) | Year 1 even start | Year 1 odd start | Year 2 even start | Year 2 odd start |
| ---: | --- | --- | --- | --- |
| 0 / 0 | Feasible | Feasible | Impossible | Impossible |
| 2.5 / 5 | Feasible | Feasible | Impossible | Impossible |
| 5 / 10 | Feasible | Feasible | Impossible | Impossible |
| 7.5 / 15 | Feasible | Feasible | Feasible | Feasible |
| 10 / 20 | Feasible | Feasible | Feasible | Feasible |

Each feasible cell retains a complete schedule with exactly one
shared request per calendar block. Requests use the measured
radiant channel where valid. Other issues use the frozen driver
proxy. The test keeps all 6,669 scored issues from the original
comparison, as well as calendar slots without a score.
[Protocol](../../../../successors/nist-room-radiant-shared-v1/protocol.json) ·
[Exact schedules and certificates](../../../../successors/nist-room-radiant-shared-v1/results/study.json)

## The shared decision changes the error bound

At 5 / 10 mK in the second-year odd alignment, the room-by-room
hindsight bounds from the trigger study fit all four limits
separately. With a single shared request, even the minimum sum
of the two rooms' MAE increases is **10.495 mK**, above their
combined 10 mK budget. This proves that a shared schedule cannot
meet both MAE limits at that allowance, independently of p95.

In the second-year even alignment at the same allowance, the
living-room p95 constraint permits at most 161 errors above its
cutoff. Even its best schedule has 166 such errors. This refutes
the shared limit before considering the other room.

The marginal living-room p95 minimum in that even alignment is
12.371 mK above the hourly reference. The retained 7.5 / 15 mK
calendars have a worst increase of 6.202 mK in MAE and 14.936 mK
in p95. Taking the exact score ratios bounds the smallest common
multiplier of both allowances between **61.855% and 74.680%**.
These endpoints come from the measured error tapes and do not
require an additional search. [Earlier marginal bounds](nist-room-radiant-trigger-findings.md)

## Verification and scope

The p95 ceiling is equivalent to a count limit on errors strictly
above it. Each choice contributes two absolute error sums and two
exceedance counts across the block. Nonnegative weights combine those
budgets. If the sum of the best weighted choices in the individual
blocks exceeds the weighted budget, every common schedule fails.
The independent audit verifies 14 feasible calendars and six
impossibility certificates. The data cover two periods in one NIST
house. The request choices use future outcomes. A causal rule and
its performance with live sensors remain to be demonstrated.
[NIST archive](https://pages.nist.gov/netzero/data.html) ·
[Verification](nist-room-radiant-shared-verification.json)

The first audit stopped at a room-order type check. The versioned
reader correction preserves the ordered labels and passes the
original capture to the same arithmetic audit.
[Corrected audit instructions](../../../../successors/nist-room-radiant-shared-v1/audit-v1.0.1/README.md) ·
[First audit failure](../../../../successors/nist-room-radiant-shared-v1/results/first-audit-attempt.json)
