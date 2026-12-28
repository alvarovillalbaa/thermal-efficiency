# Daily temperature coverage and the cost in usable decisions

Intervals sized jointly for both rooms and both leads covered **119 of
132 complete target days (90.2%)** in the February–June Year 2 comparison
with the frozen age-aware forecast. Intervals sized by lead covered
113 days. Marginal sizing covered all 96 targets on five days.
Every half-width was fixed using 143 complete Year 1 days.
[Forecast protocol](../../../../successors/nist-room-day-bands-v1/protocol.json) ·
[NIST measurements](https://pages.nist.gov/netzero/data.html)

| Age-aware band sizing | All 96 targets covered | Living room 1 h half-width (K) | Bedroom 1 h half-width (K) |
| --- | ---: | ---: | ---: |
| Marginal by room and lead | 5/132 | 0.358 | 0.395 |
| Simultaneous by lead | 113/132 | 0.911 | 1.003 |
| Joint across rooms and leads | 119/132 | 0.929 | 1.023 |

At one hour, marginal bands declared the target inside ±0.5 K of
the stale reading in 5,991 of 6,336 room-target roles. The observed
temperature was outside that excursion band in 193 of the inside
declarations. The joint bands abstained on every role at both leads.
This comparison separates coverage from the ability to make a
decision at the specified tolerance.

On all 337 complete Year 2 days, the age-aware joint bands covered
all targets on 308 days. In the matched months, joint bands around
stale persistence covered 121 of 132 days and around the model
using timely drivers covered 115. The joint half-widths at twelve
hours for the age-aware arm were 2.172 K in the living room and
1.632 K in the bedroom.
[Exact ranks, widths, days and classification counts](../../../../successors/nist-room-day-bands-v1/results/study.json)

The registered admission rule withheld 18 of 150 calendar days from
the matched Year 2 comparison because the source path was partial or
absent. A day uses 24 UTC target-hour endings in both rooms at both
leads. The sensors, rooms and days come from two operating periods of
the same test dwelling with virtual occupancy. The empirical transfer
rate is conditional on these observations and availability rules.
The ±0.5 K change from a stale reading is a diagnostic, separate from
an occupancy-based comfort limit or a plant-control validation.
[Verification](nist-room-day-bands-verification.json)
