# Reserving the NIST false-day budget while labels are pending

Apply three frozen forecast scores and two sets of Year 1 cutoffs to the
same 132 Year 2 days. A room-hour is a correct inside declaration when
all 12 future hourly mean temperatures stay within 0.5 K of the stale
temperature reading. A target day counts once if either room has a
false declaration. The 12-hour target timestamp chooses the UTC day
and month for accounting. [Previous budget study](../../docs/results/2026/11-28/nist-room-calendar-budget-findings.md) ·
[NIST data](https://pages.nist.gov/netzero/data.html)

Each declaration consumes a reservation for its target day until all
accepted paths for that day have settled or one settles as false. A
false settlement makes the reservation permanent. A correct settlement
releases the reservation when it resolves the last pending path. If
a false declaration is known on a date, further calls targeting that
date stop. The two-room policy admits a score-eligible call only when
the date is already pending or when the month has fewer than two
committed dates. The observed-only comparison uses confirmed false
dates to measure the remaining budget and also stops on known false
dates. The unrestricted comparator uses the original cutoffs.

A possible future false date must already have a reservation. Settling
a path removes a possible false date or leaves its status as pending
or confirmed. A new decision can add a date only with a free slot.
The monthly cap therefore holds for every sequence of outcomes,
including delayed or permanently missing feedback. The study compares
complete measured labels made available at each 12-hour endpoint or
at the earlier first observed breach for false outcomes. It adds
zero, six or 24 hours of hypothetical delivery delay to both.

Both rooms use the same budget. The bound covers affected UTC days.
Several false room-hours can occur on a single reserved day before
feedback arrives. Admissions require a frozen score to qualify, so
withholding a date may also withhold correct declarations. The input
cohort was screened for complete recorded paths in the previous study.
This replay evaluates those paths under causal feedback timing.

```sh
python3.12 -B run_budget.py seal
python3.12 -B run_budget.py capture --freeze-sha256 FREEZE
python3.11 -B run_budget.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_budget.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
