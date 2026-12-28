# Exact living-room tail accounting at 18 and 19 hours

The previous [spacing study](../nist-room-radiant-spacing-v1/README.md)
left 18 h and 19 h open in Year 2, UTC alignment 0. Keep its frozen issue
roster, original requests, and 10 mK MAE and 20 mK p95 margins for both
rooms. Additions are taken from the same skipped scored issues. The 17 h
witness and the 20 h exclusion remain boundary evidence.

Track one constraint as an integer state in the interval schedule. A
state at an issue with tail gain k stores the largest weighted gain on
the other three costs among schedules that remove exactly k living-room
exceedances net of additions. The recurrence considers skipping the issue
or adding its gain to a compatible earlier schedule. Negative as well as
positive tail gains stay in the table. The maximum over the admissible
tail counts bounds every schedule satisfying the living-room p95 cap.

For each registered weighting, recover a maximizing schedule. A schedule
satisfying all four budgets gives a feasibility witness. A weighted
conditional maximum below the weighted target excludes all schedules at
that spacing. If the registered projections leave a gap, retain it. The
audit rebuilds costs and verifies exclusions with a separate reverse-time
recurrence. It evaluates feasible schedules against the original forecast
errors. This measures hindsight feasibility for the archived NIST house.
[NIST data](https://pages.nist.gov/netzero/data.html)

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_tail_spacing.py seal
python3.12 -B run_tail_spacing.py capture --freeze-sha256 FREEZE
python3.11 -B run_tail_spacing.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_tail_spacing.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
