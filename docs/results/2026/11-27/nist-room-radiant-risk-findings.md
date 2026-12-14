# A December-trained request tree improves the first year and misses the second-year tail

At one shared radiant request per two-hour block, the selected tree
meets the 10 mK MAE and 20 mK p95 allowances in **two of eight**
room, year and UTC alignment comparisons. Both passes occur in
Year 1 at alignment 0. Against the original gap trigger, the
largest Year 1 p95 increase over hourly radiant falls from
**35.955 to 24.689 mK**. The corresponding Year 2 increase rises
from **38.338 to 49.792 mK**.
[Previous trigger](../11-26/nist-room-radiant-trigger-findings.md) ·
[Exact scores](../../../../successors/nist-room-radiant-risk-v1/results/study.json)

| Calendar | Scored issues | Scheduled reads on scored issues | Living-room increase MAE / p95 (mK) | Bedroom increase MAE / p95 (mK) |
| --- | ---: | ---: | ---: | ---: |
| Year 1, alignment 0 | 3,437 | 1,720 | 8.545 / 7.815 | 2.574 / −42.174 |
| Year 1, alignment 1 | 3,437 | 1,719 | 11.542 / 24.689 | 7.708 / 21.104 |
| Year 2, alignment 0 | 3,232 | 1,617 | 14.506 / 34.375 | 11.726 / 17.406 |
| Year 2, alignment 1 | 3,232 | 1,619 | 15.119 / 49.792 | 8.326 / 20.989 |

The fit pools 478 complete blocks comprising 479 distinct issues.
Both alignments reuse portions of the same issue tape. Chronological
validation on 268 and 267 issues selects a depth-three tree with
a 1 K loss surcharge for errors past the fitted tail cutoffs.
Its worst validation allowance ratio is 1.271. All ten candidates
exceed at least one validation allowance. Selection still follows
the registered rule and retains the first test outcome.

The fitted tree reads early in two cases. When bedroom air has
fallen at least 17.911 mK during the prior hour, it reads early
from 06:00 UTC onward. When bedroom air has fallen less or risen, it
reads early if living-room air has risen by more than 124.748 mK
and the issued duct temperature difference is at most 20.891343 K.
Other conditions and missing inputs defer the read. There are
82 rounds with missing first-slot inputs in each Year 1 alignment
and 311 in each Year 2 alignment, counted on the full calendar.
[Frozen protocol](../../../../successors/nist-room-radiant-risk-v1/protocol.json) ·
[Full selection ledger](../../../../successors/nist-room-radiant-risk-v1/results/calibration.json)

The forecast fits, hourly fallback and both fixed-phase controls
are inherited and reproduced. The frozen shared hindsight schedules
show that the one-read budget can attain both margins in these
calendars. The tested weather, air and HVAC rule leaves a measurable
gap to that bound. Both test years come from a single test house
and were used in the predecessor studies. Live telemetry latency,
polling cost and closed-loop thermal service remain unverified.
[Shared hindsight comparison](../11-26/nist-room-radiant-shared-findings.md) ·
[NIST measurements](https://pages.nist.gov/netzero/data.html) ·
[Verification](nist-room-radiant-risk-verification.json)
