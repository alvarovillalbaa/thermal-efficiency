# Reciprocal room-temperature forecasts in the NIST test house

A passive inter-room exchange term fits the training data with a
positive coefficient, but fails the requirement to lower one-hour
mean absolute error in both rooms in both held-out periods. With
equal assumed heat capacities, it raises main-bedroom MAE by 1.093 mK
in Year 1 and 4.057 mK in Year 2. The living-room effect changes from
an increase of 0.328 mK to a reduction of 0.146 mK. Each comparison
uses the same issues as its zero-exchange reference, restricted to
February through June. [NIST source data](https://pages.nist.gov/netzero/data.html)

| Held-out period | Room | Shared issues | Zero-exchange MAE (mK) | Equal-capacity MAE (mK) | Equal-capacity change (mK) |
|---|---|---:|---:|---:|---:|
| Year 1 | Living room | 3,555 | 100.663 | 100.991 | +0.328 |
| Year 1 | Main bedroom | 3,555 | 106.065 | 107.158 | +1.093 |
| Year 2 | Living room | 3,358 | 78.389 | 78.243 | −0.146 |
| Year 2 | Main bedroom | 3,358 | 79.113 | 83.170 | +4.057 |

## Heat-exchange model

Let `r` be the assumed bedroom-to-living-room heat-capacity ratio
and `z` the fraction of the temperature difference transferred to
the living-room increment in one hour. Exchange adds
`z × (T_b − T_l)` to the living room and
`(z/r) × (T_l − T_b)` to the bedroom. The sum of those increments
weighted by `1` and `r` is exactly zero. Along with nonnegative
outdoor and exchange coefficients, the fit bounds their sum by one
for each room, leaving a nonnegative weight on that room's initial
temperature. Intercept, electrical input and duct terms enter
separately.

The exact fit uses 4,270 paired training issues in Year 1. Both model
arms use the same input features, with `z = 0` imposed for the
reference. The fitted equal-capacity exchange coefficient is
0.032573 per hourly step. The unrestricted fit yields the same
coefficients because the passive constraints are slack. With ratios
of 0.5 and 2, `z` is 0.019787 and 0.038590, respectively. In the
common months, both alternatives also raise bedroom error in both
years.

## Larger temperature differences

In Year 2, 1,699 common-month issues start with the rooms at least
1 K apart. At equal capacities, exchange lowers living-room MAE
by 0.790 mK and raises bedroom MAE by 7.945 mK. Below 1 K, the
corresponding changes are increases of 0.514 and 0.076 mK. The sign
of the living-room benefit therefore depends on the temperature
gap in this holdout. Simple persistence gives lower common-month
Year 2 living-room error than any fitted arm.

The hourly model covers two rooms in one test house. The heat-capacity
ratios are scenario values. Measured airflow, delivered heat by room
and effective thermal mass would be needed to interpret the fitted
association as a physical conductance. The score differences describe
the retained paired time windows. Consecutive forecasts share
conditions, so day win counts are descriptive.

The independent audit checks all five constrained or unrestricted
fit certificates and 96 score blocks by recomputing residuals without
calling the fitting code. It confirms 38,043 capacity-weighted exchange
balances on the test pairs.
[Protocol](../../../../successors/nist-room-coupling-v1/protocol.json) ·
[Full results](../../../../successors/nist-room-coupling-v1/results/study.json) ·
[Verification](nist-room-coupling-verification.json)
