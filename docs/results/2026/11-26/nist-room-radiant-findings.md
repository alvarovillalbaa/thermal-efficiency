# Radiant-sensor readings improve room-air forecasts in the NIST archive

The radiant-sensor model meets the registered one-hour criterion.
It has lower mean absolute error than both the base model and the
filtered-air proxy in both rooms and both test years. The
improvement over base ranges from 8.64 to 20.07 mK. It also
beats persistence on all four one-hour mean errors. The model
uses the dry-bulb reading inside the radiant sensor at the same
published hour as the origin air measurement. [NIST data](https://pages.nist.gov/netzero/data.html)

| Test period and room | 1 h base MAE (mK) | 1 h proxy MAE (mK) | 1 h radiant MAE (mK) | 6 h persistence MAE (mK) | 6 h radiant MAE (mK) |
|:---|---:|---:|---:|---:|---:|
| Year 1 living room | 101.13 | 106.64 | 81.05 | 307.49 | 299.23 |
| Year 1 main bedroom | 106.32 | 114.17 | 90.69 | 259.15 | 248.70 |
| Year 2 living room | 78.72 | 94.10 | 60.87 | 297.33 | 288.49 |
| Year 2 main bedroom | 78.93 | 107.23 | 70.29 | 265.51 | 260.17 |

At six hours the held radiant state lowers MAE relative to the
held and dynamic air proxy in all four comparisons. Its advantage
over persistence is 5.34–10.45 mK. Six-hour p95 absolute error
relative to persistence rises in the Year 1 living room from
860.69 to 870.72 mK and in the Year 2 bedroom from 642.57 to
647.26 mK. It falls in the other two cases. All six-hour models
hold weather and HVAC at issue. [Air-proxy study](nist-room-thermal-memory-findings.md)

All 4,147 inherited training origins and all parent evaluation
origins survive the 10–40 °C sensor screen. The one-hour scores
use 3,441 and 3,237 February–June origins in Years 1 and 2.
The corresponding six-hour counts are 3,425 and 3,212. At an
origin radiant-to-air difference of at least 0.5 K, Year 1
contributes only eight living-room and five bedroom origins.
Year 2 contributes none.

The fitted coefficients are predictive weights for one house.
The archived release-time convention and the sensor's location
matter to these results. Identifying radiative heat transfer,
forecasting with live driver inputs, and estimating comfort or
energy savings need separate evidence.

[Protocol](../../../../successors/nist-room-radiant-v1/protocol.json) ·
[Exact results](../../../../successors/nist-room-radiant-v1/results/study.json) ·
[Verification](nist-room-radiant-verification.json)
