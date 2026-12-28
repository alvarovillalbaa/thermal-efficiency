# A shared or per-day cap on false room-hours

On the 132 matched NIST Year 2 target days, two ways to cap
incorrect room-hour declarations at four per month changed
which policy retained more correct calls. With 12-hour endpoint
feedback, two room-hour slots per day retained **20 correct
calls**, versus **13** with four shared monthly slots. With no
added delay after the first observed breach, the shared pool
retained **26**, versus **20** with the per-day policy. Both
also retain the existing limit of two affected dates per month.
[NIST measurements](https://pages.nist.gov/netzero/data.html) ·
[Method](../../../../successors/nist-room-hour-budget-v1/README.md)

The primary comparison uses the direct forecast of the 12-hour
peak and separate Year 1 cutoffs by month and room. “False calls”
counts across the entire replay. The maximum-month column tests
the four-call cap in each month independently.

| Feedback, zero added delay | Allocation | Correct calls | False calls | Max false calls in a month | Max false calls on a day | Path exceedance (K·h) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 12-hour endpoint | Date cap only | 64 | 48 | 23 | 22 | 188.75 |
| 12-hour endpoint | Four per month | 13 | 10 | 4 | 4 | 77.06 |
| 12-hour endpoint | Two per day | 20 | 9 | 4 | 2 | 42.59 |
| First observed breach | Date cap only | 55 | 17 | 12 | 8 | 45.36 |
| First observed breach | Four per month | 26 | 9 | 4 | 3 | 42.91 |
| First observed breach | Two per day | 20 | 9 | 4 | 2 | 42.59 |

Per-day allocation limits each date to two false room-hours.
At the four-per-month setting over all 36
forecast, cutoff and delivery combinations, it retained more
correct calls in 11 cases, fewer in 22 and the same in three.
It issued fewer false calls in 10 and the same number in 26.
All 288 new policy replays respected both caps at their
registered capacities. The date-only comparison reached 25
false room-hours in a month elsewhere in the grid.
[Complete replay](../../../../successors/nist-room-hour-budget-v1/results/study.json)

Path exceedance sums the positive excess beyond 0.5 K over
the twelve measured hourly means for each false call.
Overlapping calls can include the same measurement. The
worst single-hour excess in the six primary cases stays at
**3.095 K** beyond the band, even though the count and total
exceedance drop. The monthly cap constrains the number of
false declarations. The replay leaves continuous temperature,
actual feedback latency, transfer to other buildings and
energy use open.
[Earlier date-only comparison](../11-28/nist-room-causal-budget-findings.md) ·
[Verification](nist-room-hour-budget-verification.json)

The independent audit rebuilt all 6,336 issue roles and 76,032
future hourly values. It matched 50,160 decisions in the new
policy replays and all 36 date-only decision digests. The
Gitless export replayed the capture byte for byte in Python
3.11 and passed the independent audit in Python 3.12.

## Replay from the owner repository

```sh
study=successors/nist-room-hour-budget-v1
freeze=965efec84f668dde33325ab0d2e2abf86a7fa20522e83bc68fdaa1c057f4cf90
capture=2a01e8c024532c62431816291eb303b99904e11a886a82fead601b1d33579c42
python3.11 -B "$study/run_hour_budget.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/run_hour_budget.py" audit --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B tools/verify_nist_room_hour_export.py --freeze-sha256 "$freeze" --study-sha256 "$capture" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
