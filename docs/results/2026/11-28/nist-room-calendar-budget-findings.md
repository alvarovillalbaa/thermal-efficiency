# A pooled false-day budget hides concentrated errors in NIST forecasts

For the endpoint score, selecting thresholds by room and target
month on Year 1 raises correct inside declarations from **12 to 46**
on the 132 matched Year 2 days. False declarations rise from 18 to
30 and occur on **8 days** instead of 14. The eight days satisfy
the pooled limit of 13. All 76 declarations occur in February,
which has 27 admitted days. February alone therefore has eight
false days against a monthly allowance of two.
[NIST house measurements](https://pages.nist.gov/netzero/data.html) ·
[Previous fixed-score study](nist-room-peak-forecast-findings.md)

Both analyses use the frozen forecasts and recorded labels. An inside label
requires all twelve future hourly means to stay within 0.5 K of
the stale room average. The two rooms share a daily error count.
Fitting uses only the 143 Year 1 calibration days and the earlier
13-day allowance. The table reports matched Year 2 results from
fixed Year 1 thresholds.

| Frozen score | Earlier global rule, correct / false days | Pooled month-room rule, correct / false days | Monthly-capped fit, correct / false days |
|---|---:|---:|---:|
| Absolute twelve-hour endpoint change | 12 / 14 | 46 / 8 | 27 / 10 |
| Maximum of the four forecast leads | 4 / 1 | 81 / 15 | 9 / 14 |
| Direct twelve-hour peak forecast | 0 / 2 | 211 / 28 | 222 / 31 |

The monthly-capped fit limits each Year 1 month to the integer floor
of 10% of its admitted days. None of the three rules transfers within
every Year 2 monthly cap. For the endpoint score, the new fit abstains
in February and makes 27 correct and 10 false declarations across
the remaining months. Its May and June counts are three and four
false days, respectively, against two each. The endpoint month-room
rule with a pooled budget is the only one of the nine transferred
score and threshold-family combinations to improve correct coverage
over 12 while using at most 13 false days.
[Full pooled results](../../../../successors/nist-room-calendar-frontier-v1/results/study.json) ·
[Month-by-month transfer](../../../../successors/nist-room-month-guard-v1/results/study.json)

The Year 2 label-informed diagnostic quantifies available ranking
capacity on these exact rows. With a pooled budget of 13 and
month-room cutoffs, the direct peak score can correctly declare
885 room-hours. With separate monthly budgets, its maximum is
161. The corresponding monthly diagnostic maxima for the endpoint
and maximum of four leads are 30 and 68. Those optima use measured
Year 2 outcomes and are retrospective bounds.

The independent audit verifies 2,493 integer budget points,
all nine pooled transfers and 30 local monthly optima. The
chronological reconstruction uses the recorded measurements and
the original forecast issue clocks. Independent operating years,
subhourly excursions, occupied comfort and prospective error
calibration remain open.
[Pooled audit](../../../../successors/nist-room-calendar-frontier-v1/results/audit.json) ·
[Monthly audit](../../../../successors/nist-room-month-guard-v1/results/audit.json) ·
[Verification](nist-room-calendar-budget-verification.json)

## Replay from the owner repository

```sh
python3.11 -B successors/nist-room-calendar-frontier-v1/run_frontier.py replay \
  --freeze-sha256 2c00b6327350d13d6bd8f875ee068d4e026b44f6170db64f1e28cad5aa740519 \
  --study-sha256 a4936b68eaea60a57955c1a19b6ad381ae6b604e0ce02e9b5c7ff1123ac1c837
python3.11 -B successors/nist-room-month-guard-v1/run_guard.py replay \
  --freeze-sha256 f919d5ead407c0713ed06aca9d16755e2d2d160bf96eff5e632e37dd6c67019c \
  --study-sha256 78f939aedf322fb6430cd5c88169190392eef009bbbf879f0f73cabd2cd854fe
```
