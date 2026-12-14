# Independent alert and confirmation delays in NIST room forecasts

The [room-hour budget study](../nist-room-hour-budget-v1/README.md)
adds the same delay to false alerts and correct confirmations.
This successor varies those delivery times independently. A true
inside declaration can release its reservation when the complete
path arrives. A false declaration is reportable at the endpoint or
at the first observed breach, depending on the feedback clock.

All issue and observation times lie on the UTC hour grid. For an
integer number of hours between a raw result and a later issue,
the release is eligible when the added delay is no greater than
that integer. Hence any delay in `(h−1, h]` has the same effect as
`h`, and zero is a singleton. The replay enumerates every pair of
these classes through 24 hours. An issue consumes a reservation
using only results delivered by its issue time. This gives exact
coverage of the two continuous delay ranges under the fixed-lag
model and hourly observation schedule.

The shared allocation has four slots per UTC target month. The
daily allocation has two slots per target day and at most two
outstanding or confirmed-false target dates per month. A correct
result frees its reservation on delivery. A false result makes
its charge permanent and closes further declarations for that
date. All admitted false paths remain counted even if their
feedback arrives after the last issue. The two budgets therefore
hold for every tested delay.

The six frozen score and cutoff groups retain both feedback clocks
and the complete 132-day cohort. Candidate forecasts and thresholds
come from the earlier study. The independent audit reconstructs the
literal scores and decides every admission from the timestamped
history, then checks the identical-delay cases against the archived
decisions. Degree-hours sum distinct false forecast paths and can
count the same measured hour in overlapping paths.
