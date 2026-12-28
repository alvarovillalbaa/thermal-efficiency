# EN-04: continuous occupied discomfort on fixed thermal commands

Date: 2026-11-18. This [successor](../../../../successors/continuous-comfort-v1.0.1/README.md)
integrates positive temperature deviation outside the occupied comfort band
along the original main-v2 actual held thermal commands. It carries a continuous
RC state from the original initial temperature, without resetting to rounded
native endpoints or rerunning feedback. Original energy, cost, shortfall,
terminal-stock, statuses and failed surrogate findings are unchanged.

All1296 exposed source rows remain accounted:864 heating/cooling rows supply
20736 building intervals;432 process rows are explicitly not applicable.
Their service is heat rate and loop conditions, not simulated zone temperature.
They receive no fabricated zero-comfort success. These are reused synthetic
fixtures, with zero new measurements or holdouts.

| Source fault | Building rows | Continuous discomfort below endpoint estimate | Within1e-12Kh guard |
|---|---:|---:|---:|
| Actuator delay | 144 | 52 | 92 |
| Demand spike | 144 | 8 | 136 |
| Sensor bias | 144 | 144 | 0 |
| Forecast error | 144 | 0 | 144 |
| Map error | 144 | 0 | 144 |
| Nominal | 144 | 0 | 144 |
| Total | 864 | 204 | 660 |

The greatest absolute difference is about0.569662Kh: the heating-r2-w3,
actuator-delay,storage,predictive row changes from2.379868 to1.810206Kh.
The largest relative difference occurs on a much smaller quantity: the
cooling-r1-w3,actuator-delay,storage,rule row changes from0.003010897 to
0.000089033Kh (about97.04% lower). These changes measure the same held-command
trajectory differently; they are not improved physical service or energy savings.

The source matrix happens to yield only lower or matching continuous values.
The endpoint rectangle is **not a general upper bound**: an authored analytic
recovery control ends inside the band after accumulating earlier discomfort,
demonstrating the opposite bias. This mathematical control is distinct from
new source-study observations.

At the inherited1e-6Kh comfort-only diagnostic,660 building rows pass and204
fail under both metrics: **zero classification changes**. The admitted source
rows retain574 native feasible and290 infeasible statuses, which also include
other service obligations. The complete original study still retains862
feasible and434 infeasible rows. No new overall feasibility or ranking is inferred.

All frozen integration-width gates pass. Reconstructed endpoints stay within
about1.086e-14K of native endpoints, below the preregistered1e-9K arithmetic
guard. The new trajectory uses exact-real source coefficients and full carried
state enclosures; it does not claim bit-identical binary64 interval restarts.

The primary method bounds each positive-part integral using analytic exponential
primitives and conservative dyadic crossing cells. A separate Decimal80
implementation uses analytic logarithmic crossing times and its own state carry.
Its172800 checks cover20736 phases and864 aggregates:151200 scalar containments
and21600 residual checks. Every primary zone-balance enclosure includes zero.
Signed environmental exchange remains explicit. Shared source decoding and the
RC derivation remain assumptions; no formal-proof or empirical guarantee follows.

Version1 first completed the matrix and passed the independent integral audit.
Subsequent exact readback rejected an unordered source-endpoint-gap interval:
context-sensitive Decimal absolute value had rounded its upper endpoint inward.
The [deviation](../../../../successors/continuous-comfort-v1.0.1/deviation.json)
records the exact counterexample. Version1.0.1 changes only that diagnostic to
context-free absolute value and an ordered-interval guard. All original
functional bounds remain byte-for-byte identical and the first artifacts stay frozen.

Verification includes19 original T2 analytic controls and4 diagnostic controls
per Python3.11/3.12 runtime, four exact offline corrected-version phase replays,
17715 exact-rational grouped readback predicates,20736 CSV endpoint/blank checks,
eight in-memory domain-forgery refusals and six new FND-01 artifacts with three
tamper refusals. Native22 unit tests, full1296-row/31104-interval verification,
main replay, report replay and26 FND-01 envelopes plus the linked bundle pass.

The historical pilot replay rejects the current native source version: three
files differ from that pilot's frozen hashes. This turn did not change those
native files or its freeze, and did not run an archived-source export. The
[refusal record](continuous-comfort-native-pilot-refusal.json) preserves that
limit rather than promoting the current-main replay into pilot proof.

See the [exact analysis](continuous-comfort-analysis.json),
[complete table](continuous-comfort.csv) and [verification](continuous-comfort-verification.json).
Measured building/equipment identification,humidity,ventilation,within-hold
disturbances and physical comfort remain open. No BOPTEST/EnergyPlus run,
floor-area normalization, equipment-efficiency improvement or authority follows.
Storage Guard measured17.1GiB free against34.0GiB required; no installation,
large checkout,copied source export or fresh-install proof was attempted.
