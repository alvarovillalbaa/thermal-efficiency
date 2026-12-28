# Constant radiant sensor bias changes the tolerance of the NIST schedules

On the same 3,232 issues in NIST Year 2 UTC alignment 0, the
19 h schedule with 138 added reads tolerates **±358 µK** of
constant bias per room. Its radius under the earlier independent
reading errors is **±5 µK**. The archived 18 h schedule tolerates
**±1,201 µK** of constant bias. The bias can differ across rooms
and stays fixed over time within each room.
[NIST NZERTF archive](https://pages.nist.gov/netzero/data.html) ·
[Earlier independent-error comparison](nist-room-radiant-radius-findings.md)

| Fixed schedule | Added reads | Independent radius (µK) | Constant bias radius (µK) | First failing living-room bias (µK) | Limit exceeded |
| --- | ---: | ---: | ---: | ---: | --- |
| Archived, 18 h | 146 | 77 | 1,201 | −1,202 | p95 tail count |
| Archived, 19 h | 140 | 0 | 3 | +4 | Absolute-error sum |
| Radius-5 witness, 19 h | 139 | 5 | 381 | +382 | Absolute-error sum |
| Minimum-count radius-5 witness, 19 h | 138 | 5 | 358 | +359 | Absolute-error sum |

For the 18 h schedule, the living-room tail first exceeds the
allowed count by one while the error sum remains within its budget.
For the 138-read schedule, a +359 µK bias exceeds the living-room
absolute-error sum budget by 5 µK across all scored issues.
The certificates cover all lower integer biases in both directions.
An intermediate offset can fail the tail count even when both
endpoints pass, so the analysis bounds each interval before
certifying it.

The figures compare four previously selected schedules. Their
ordering leaves open the optimum under constant bias among all
schedules at either spacing. The model adds bias after screening
and quantization, leaves the hourly reference nominal, and keeps
driver fallbacks unchanged. Instrument accuracy and prospective
performance remain unverified.
[Frozen method](../../../../successors/nist-room-radiant-bias-v1/README.md) ·
[Exact interval certificates](../../../../successors/nist-room-radiant-bias-v1/results/study.json) ·
[Verification](nist-room-radiant-bias-verification.json)
