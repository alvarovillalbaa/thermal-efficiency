# Margins of simultaneous NREL auxiliary-runtime rank reversals

With **2 °F of temperature-bin transport per site** and a uniform fleet
average, nine auxiliary-runtime comparisons reverse simultaneously by
at least **1.18333 percentage points** each. The largest common margin
for ten pairs is **0.01667 percentage points**. Holding each site's mean
at **20 °F** allows six reversals by **0.275** points each and seven by
**0.0875**. All margins include adverse rounding of the archived table.

## What survives a minimum margin

| Transport per site | Site means | Any strict reversal | At least 0.10 pp | At least 0.50 pp | At least 1 pp |
|---:|---|---:|---:|---:|---:|
| 0.5 °F | Flexible | 3 | 3 | 3 | 2 |
| 0.5 °F | Fixed at 20 °F | 2 | 2 | 0 | 0 |
| 1 °F | Flexible | 7 | 6 | 5 | 4 |
| 1 °F | Fixed at 20 °F | 4 | 3 | 3 | 3 |
| 2 °F | Flexible | 10 | 9 | 9 | 9 |
| 2 °F | Fixed at 20 °F | 7 | 6 | 5 | 5 |

At 2 °F with flexible means, the nine-pair witness reverses comparisons
1–5, 1–7, 1–11, 4–6, 4–10, 5–7, 5–11, 7–11, and 8–12. A witness for
the largest single contrast reverses Sites 8 and 12 by 14.21667 points
with flexible means or 5.8375 points with fixed means. The exact output
gives all 33 cardinality optima and their attaining temperature weights.

The analysis reweights auxiliary-heating runtimes outside defrost from
Table 12 for eleven all-electric sites at six temperature-bin centres
from 10 to 30 °F. The transport budget is a bound on the average bin-centre
displacement from uniform weights at each site. A large reversal margin
means the rank difference under an allowed weather mix exceeds table
rounding. The reported quantity is a share of heating time. Estimating
electricity use or attributing a difference to heat-pump performance
requires service and energy measurements. [NREL Table 12 and method](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=69)

The independent checker verified 94 exact subset linear programs, 132
candidate-screen extrema, and all 55 pair margins at each of the 33
attaining mixtures. A network-denied replay reproduced the saved bytes.
The native synthetic verifier also replayed 1,296 rows and checked
31,104 intervals. Its command-line entry point rewrote the older local
verification receipt's timing diagnostics. The previous timing values
could not be recovered in this run.

[Protocol](../../../../successors/nrel-fleet-weather-margin-v1/protocol.json) ·
[Exact output](../../../../successors/nrel-fleet-weather-margin-v1/results/study.json) ·
[Verification](nrel-fleet-weather-margin-verification.json) ·
[Earlier strict count](../12-03/nrel-fleet-weather-reversals-findings.md)
