# Extra radiant reads on the frozen NIST schedule

Keeping the December-trained tree, the exact minimum additional shared reads
is **0, 18, 74 and 85** across the four year and UTC alignments. A
December-selected trigger improves the number of passing room comparisons
from **2 of 8 to 5 of 8**. Every tested causal policy still exceeds the
registered limits somewhere. [Frozen protocol](../../../../successors/nist-room-radiant-topup-v1/README.md)

## Exact retrospective minimum

Each issue has two archived one-hour forecast errors per room, one for a
radiant request and one for driver-only operation. Keep the baseline requests,
the forecast parameters and the invalid-sensor fallback fixed. For each room,
convert the 10 mK MAE limit above hourly radiant to a cap on the sum of
absolute errors. Convert the 20 mK p95 limit above hourly radiant to a cap
on exceedance counts. With the nearest-rank p95, at most
`floor(0.05 * n)` errors may lie strictly above that ceiling.

An extra read changes the four costs at its own issue. For each cost in
deficit, even the largest reductions at the best selected issues must cover
the deficit. This yields a lower bound by sorting the reductions separately
per coordinate. The largest coordinate bound is attained by a single
schedule meeting all four caps in each calendar. Living-room MAE supplies the
binding lower bound wherever extra reads are needed.

| Test year | UTC block alignment | Scored issues | Baseline reads on scored issues | Exact additional reads |
| --- | ---: | ---: | ---: | ---: |
| Year 1 | 0 | 3,437 | 1,720 | 0 |
| Year 1 | 1 | 3,437 | 1,719 | 18 |
| Year 2 | 0 | 3,232 | 1,617 | 74 |
| Year 2 | 1 | 3,232 | 1,619 | 85 |

The largest minimum is 2.63% of scored Year 2 issues. These minima are
conditional on preserving the tree and exploit realized forecast errors.
The earlier shared-schedule study allowed moving base requests within each
block and found that one per block was feasible in hindsight.
[Frozen tree](nist-room-radiant-risk-findings.md) ·
[Movable schedule](../11-26/nist-room-radiant-shared-findings.md)

## Chronological replay

For each allowance, choose from 13 candidates using the late December
validation segment only. The replay admits one additional request every 5,
10, 20 or 40 two-hour blocks, with unused allowances accumulating. The
uniform control takes the first eligible issue on the driver tape whenever
allowance is available. All full-calendar requests count, including those
outside the scoring months. The Year 2 calendar therefore consumes more
allowance than its scored requests indicate.

| Blocks per extra request | December-selected trigger | Selected pass count | Uniform pass count | Selected worst MAE increase | Selected worst p95 increase |
| ---: | --- | ---: | ---: | ---: | ---: |
| 40 | Carried radiant-gap disagreement ≥ 200 mK | 2 of 8 | 3 of 8 | 14.195 mK | 38.338 mK |
| 20 | Prior-hour air change ≥ 400 mK | 4 of 8 | 3 of 8 | 13.485 mK | 37.244 mK |
| 10 | Carried radiant-gap disagreement ≥ 100 mK | 5 of 8 | 3 of 8 | 12.411 mK | 37.279 mK |
| 5 | Prior-hour air change ≥ 50 mK | 4 of 8 | 5 of 8 | 11.390 mK | 36.608 mK |

At one extra request per ten blocks, the selected trigger passes both Year 1
alignments. Year 2 accounts for all three failures, even though the trigger
spends 179 extra requests at scored issues in each Year 2 alignment. The
unchanged tree's worst increases are 15.119 mK MAE and 49.792 mK p95. The
disagreement score compares the forecast from available drivers with a
forecast from the most recent purchased radiant-air gap. Missing or stale
cache uses the inherited risk score of 160 mK.

The audit reconstructs the 16 lower bounds, all four hindsight schedules,
104 validation calendar comparisons and 32 causal policy-calendar
comparisons. The chronological replay assumes the archived issue labels
represent availability and reuses earlier challenge cohorts from one NIST
house. Real telemetry timing, sensor polling cost and transfer to another
building remain open. [Verification](nist-room-radiant-topup-verification.json) ·
[NIST archive](https://pages.nist.gov/netzero/data.html)
