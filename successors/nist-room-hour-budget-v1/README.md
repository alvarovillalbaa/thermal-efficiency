# Limiting false room-hours in the NIST room-temperature replay

The previous controller caps the number of dates with an
incorrect 12-hour inside declaration at two per UTC target
month. Multiple rooms or issue hours can still consume the same
date reservation. Here each unresolved declaration also consumes
a room-hour slot. The same three forecasts, two Year 1 cutoff
families, delivery clocks and matched Year 2 roles are replayed.
[Date-only study](../nist-room-causal-budget-v1/README.md) ·
[NIST measurements](https://pages.nist.gov/netzero/data.html)

The shared-month policy reserves 2, 4, 8 or 16 room-hours per
target month. Each pending path occupies one slot until a
correct result frees it or a false result makes it permanent.
The per-day policy instead reserves 1, 2, 4 or 8 room-hours for
each active target date. Both policies preserve the earlier cap
of two affected dates and the stop on confirmed false dates.
The target date is that of the twelve-hour endpoint.

An eventual false declaration always has either an unresolved
reservation or a recorded false outcome. The shared-month
occupancy never exceeds its monthly capacity. With per-day
allocation, each of at most two dates containing false calls
can contain at most its daily capacity. These counting bounds
also hold if feedback is delayed indefinitely.

The replay reports accepted and rejected declarations, the
maximum number of false calls on one date, and the sum and
maximum of positive temperature excess above the 0.5 K band.
For the sum, each recorded hourly mean represents one hour per
accepted path. Overlapping paths intentionally repeat measured
hours. The sum describes forecast errors on those paths.
It leaves continuous thermal comfort, new homes and energy
use outside the scope of this archived replay.
