# A slow temperature state in the NIST test house

Adding a passive slow state increases February–June one-hour mean
absolute error in both rooms in both test years. In Year 2 the increase
is **15.39 mK in the living room and 28.31 mK in the main bedroom**.
At six hours, the slow state lowers MAE relative to the fitted base
model in all four room-year comparisons. Holding the last measured
temperature has lower six-hour MAE than the slow-state model in all
four comparisons. [NIST source](https://pages.nist.gov/netzero/data.html)

| Test period and room | 1 h base MAE (mK) | 1 h slow-state MAE (mK) | 6 h base MAE (mK) | 6 h slow-state MAE (mK) | 6 h persistence MAE (mK) |
|:---|---:|---:|---:|---:|---:|
| Year 1 living room | 101.13 | 106.64 | 381.95 | 339.39 | 307.49 |
| Year 1 main bedroom | 106.32 | 114.17 | 294.65 | 263.01 | 259.15 |
| Year 2 living room | 78.72 | 94.10 | 368.70 | 348.02 | 297.33 |
| Year 2 main bedroom | 78.93 | 107.23 | 291.53 | 289.21 | 265.51 |

The model filters previously released room measurements with an hourly
retention selected inside Year 1 training. The retention of 7/8 gives a
one-hour inner-validation MAE of 131.91 mK across the two rooms. The
one-hour outer comparisons use 3,441 and 3,237 paired issues in Years 1
and 2. The corresponding six-hour counts are 3,425 and 3,212. Both
horizons use the same starting information for every arm.

The fit with both slow-state and reciprocal terms puts the shared
exchange coefficient exactly at zero. The two models with memory
produce identical forecasts. The time-filtered state can account for
some association that the exchange-only fit captures. Conductance
identification would require additional measurements or excitation.

Year 1 one-hour p95 absolute error decreases with memory in both rooms.
Year 2 p95 increases in both. The six-hour comparisons hold issue-time
weather and HVAC inputs for every step. The filtered state is a
temperature-history surrogate. The data cover one test house and leave
wall temperature, effective capacity and performance with future
weather or HVAC forecasts unverified. [Building model identification](https://orbit.dtu.dk/en/publications/identifying-suitable-models-for-the-heat-dynamics-of-buildings/)

[Protocol](../../../../successors/nist-room-thermal-memory-v1/protocol.json) ·
[Exact results](../../../../successors/nist-room-thermal-memory-v1/results/study.json) ·
[Verification](nist-room-thermal-memory-verification.json)
