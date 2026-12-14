# A causal monthly cap for NIST room temperature declarations

Reserving two false-day slots per target month keeps every one of
36 replay variants within the cap on the **132 matched Year 2 days**.
Waiting for confirmed false days before withholding declarations
exceeds the cap in **11 of 36 variants**, reaching three false
days in a month. Both policies use the same frozen Year 1 thresholds.
[NIST test-house data](https://pages.nist.gov/netzero/data.html) ·
[Prior calendar transfer](nist-room-calendar-budget-findings.md)

The table reports correct room-hours, false room-hours and the
largest monthly number of false days, in that order. The three
score rules use the separate-month Year 1 cutoffs. In this primary
comparison, labels settle at the 12-hour endpoint with zero added delay.

| Frozen forecast score | Unrestricted cutoffs | Count only confirmed false days | Reserve a slot for each pending day |
| --- | ---: | ---: | ---: |
| Absolute 12-hour endpoint change | 27 / 10 / 4 | 21 / 7 / 2 | 21 / 7 / 2 |
| Largest absolute forecast at four leads | 9 / 25 / 8 | 5 / 12 / 3 | 5 / 10 / 2 |
| Direct forecast of the 12-hour peak | 222 / 155 / 22 | 65 / 48 / 2 | 64 / 48 / 2 |

For the direct-peak rule with reservations, reporting the first
hourly breach as soon as its average is complete reduces false
room-hours from **48 to 17** and correct room-hours from **64 to 55**.
Both variants record six false dates, two in each of April, May
and June. With endpoint feedback, adding six hours of
delivery delay leaves 53 correct and 49 false declarations. Adding
24 hours leaves 44 correct and 49 false.
[Full policy results by month and timing](../../../../successors/nist-room-causal-budget-v1/results/study.json)

The reservation uses a slot for each target date with an accepted
path still unresolved and retains the slot if an error is confirmed.
Release events are available only at their registered clocks. The
counting guarantee covers false days for the declarations the
controller issues. Multiple room-hours can still be wrong on one
day. The archived cohort was screened for complete measurement
paths. It supplies no evidence of live delivery timing, subhourly
temperature stability, occupant comfort or energy savings.
[Method](../../../../successors/nist-room-causal-budget-v1/README.md) ·
[Verification](nist-room-causal-budget-verification.json)

## Replay

```sh
study=successors/nist-room-causal-budget-v1
freeze=9ed5727be96d91a027935b3b85ddd9ad2fb75bcae86ab834c80a65f6d05bf709
capture=3f3559d4860baef417790363c7070c5861976f610fe4fdaf217c19b8c916524b
python3.11 -B "$study/run_budget.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/audit_budget.py" --freeze-sha256 "$freeze" --study-sha256 "$capture"
```
