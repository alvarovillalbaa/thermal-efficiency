# Simultaneous NREL rank reversals under fleet-wide weather balance

At **2 °F** of transport per site away from equal temperature-bin
weights, **ten of 55** NREL auxiliary-runtime comparisons can reverse
simultaneously through all admitted display rounding. The average
weather mixture across the eleven all-electric sites stays uniform.
Fixing every site's mean temperature at **20 °F** lowers the exact
maximum to **seven**. [Exact results and attaining site mixtures](../../../../successors/nrel-fleet-weather-reversals-v1/results/study.json)

| Transport budget per site | One shared change in weather mix | Separate site mixes, uniform fleet average | Separate site mixes, uniform fleet average and fixed site means |
|---:|---:|---:|---:|
| 0.5 °F | 1 | 3 | 2 |
| 1 °F | 2 | 7 | 4 |
| 2 °F | 4 | 10 | 7 |

The shared-mix column comes from the earlier study, whose common
mixture can move away from uniform. Fleet-wide balance lets other
sites compensate for the changes in an individual comparison.
The earlier pair-wise balance condition assigns that compensation to
the other site in each pair. The two conditions define different
sets of weather mixtures.
[Shared weather study](nrel-joint-weather-reversals-findings.md) ·
[Pair-wise weather study](nrel-paired-weather-mismatch-findings.md)

At 2 °F with fixed site means, the attaining witness reverses
comparisons **1–5, 1–11, 4–6, 4–7, 5–11, 6–7 and 8–12**.
Its smallest adverse-rounding margin is **0.0875 percentage points**
of auxiliary runtime. The ten-pair witness with flexible site means
has a smallest margin of about **0.0167 percentage points**.
These margins describe the recorded witnesses.

The audit verifies the single-site extrema, every searched subset's
exact primal and dual certificates, and all 55 comparisons at each
attaining fleet mixture. It reconstructs the conflict search to exclude
larger counts. Python 3.11 reproduced the frozen outcome and Python
3.12 verified the certificates in a Gitless stage. The native EN-04 verifier also
replayed 1,296 rows and checked 31,104 intervals.
[Method](../../../../successors/nrel-fleet-weather-reversals-v1/README.md) ·
[Replay and audit](nrel-fleet-weather-reversals-verification.json)

The result concerns sensitivity of reported auxiliary heating runtime
outside defrost over six temperature-bin centres. Actual hourly
weather, electricity use, heating service and equipment attribution
require separate evidence.
