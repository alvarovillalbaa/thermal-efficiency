# EN04: daily weather phase consumes compressor-cycle comfort margin

Adding an authored 24 h outdoor sinusoid reduces universal-phase feasibility
from 14 of 27 inherited dwell pairs at zero amplitude to 11 at ±1 K. None
passes at ±3 K. At ±5 K, even the limiting constant-heat modulator fails the
same comfort band. These are conditional thermal results for a bounded steady
RC response, without new weather observations or equipment calibration.

The [protocol](../../../../successors/weather-phase-v1/protocol.json),
[inputs](../../../../successors/weather-phase-v1/inputs.json),
[derivation](../../../../successors/weather-phase-v1/reference.md) and
[source binding](../../../../successors/weather-phase-v1/source-binding.json)
were locally frozen before the first complete matrix. All source C, H, full
heat, mean outdoor temperatures, comfort bounds, duties and dwell pairs remain
unchanged. The daily period and amplitudes are new authored sensitivities.

## Sharp phase bound and dwell exclusion

Linearity gives the constant-forcing periodic temperature plus a filtered
sinusoid. With C/H = 25 h, the indoor/outdoor amplitude gain is enclosed by
**[0.15103599, 0.15103600]**. For any cycle period L, the sharp envelope over
every weather phase is `[Tmin(L) − A G, Tmax(L) + A G]`. Each boundary can be
attained by choosing a phase at a cycle extremum. The violating phase can
differ between boundaries; a failed universal certificate does not imply that
every phase fails. No commensurability of the two periods or sampled extrema
is assumed.

The inherited base Tmin decreases and Tmax increases with L. Therefore a
failure at `Lmin = max(on_min/d, off_min/(1−d))` excludes all longer periods
in this same one-on/one-off family. All 108 amplitude/dwell combinations remain
in the [case table](weather-phase-cases.csv), including 83 excluded cases.

| Outdoor mean °C | Amplitude K | Maximum period h, outward | Feasible dwell pairs | Excluded |
|---|---|---|---|---|
| -10 | 0 | [1.38138484, 1.38138581] | 4 | 5 |
| -10 | 1 | [0.96491336, 0.96491433] | 4 | 5 |
| -10 | 3 | [0.12988185, 0.12988282] | 0 | 9 |
| -10 | 5 | no positive period | 0 | 9 |
| 0 | 0 | [1.81633758, 1.81633854] | 4 | 5 |
| 0 | 1 | [1.27020740, 1.27020836] | 4 | 5 |
| 0 | 3 | [0.17138004, 0.17138100] | 0 | 9 |
| 0 | 5 | no positive period | 0 | 9 |
| 10 | 0 | [3.60820293, 3.60820389] | 6 | 3 |
| 10 | 1 | [2.53254127, 2.53254223] | 3 | 6 |
| 10 | 3 | [0.34431076, 0.34431172] | 0 | 9 |
| 10 | 5 | no positive period | 0 | 9 |

Exact rational brackets and all 264 period queries remain in the study; the
[limit table](weather-phase-limits.csv) displays bounds outward to eight places.
The positive-period bounds at 3 K are too short for every inherited dwell pair.
At 5 K, the oscillation alone exceeds the ±0.5 K comfort margin, independently
of compressor dwell. A zero-period limit is never emitted as a physical cycle.

As a worked example selected after capture, at mean 10°C the duty is 3/32.
A minimum on time of 1/4 h requires L ≥ 8/3 h. That fits below the old 3.6082 h
limit but exceeds the new 2.5326 h upper bound at 1 K. All three off-time
variants of that on-time therefore lose their universal-phase certificate.
This excludes the registered family, rather than arbitrary feedback control.

## Reserve in old certificates

For each base-feasible dwell pair, the greatest tolerable outdoor amplitude is
`min(Tmin(Lmin)−low, high−Tmax(Lmin))/G`. The
[reserve table](weather-phase-reserves.csv) retains all 27 pairs, with no invented
amplitude ceiling for the 13 already infeasible at zero amplitude.

The same calculation on the unchanged 14 old near-limit witnesses gives a
maximum upper bound of **0.00000165 K** of outdoor amplitude. All 14 therefore
fail universal robustness at 1 K. They were deliberately near the constant-input
comfort boundary; this result measures their missing weather margin and does
not invalidate their original constant-forcing arithmetic. The
[legacy table](weather-phase-legacy.csv) retains the original periods.

## Verification and remaining boundary

The primary uses rational positive exponential Taylor sums, a Machin identity
for pi and integer-square-root enclosures. The audit imports no primary physics
code: it uses two affine cycle maps, degree 80/81 alternating exponential
polynomials, a different arctangent identity for pi and rational root bisection.
It verifies 413 base-temperature pairs with both independent rational and
Decimal100 calculations, all 108 cases, 27 reserves, 14 old witnesses and nine
positive-period boundaries. This is checked authored mathematics, without a
formal proof assistant or empirical confidence interval.

Both phases replay exactly in Python 3.11 and 3.12, four phase replays total.
Sixteen exposed algebra/domain controls pass in each runtime. Twelve complete
report corruptions are refused. Five FND-01 artifacts and 15 structured tamper
refusals pass after an explicit adapter correction: the
[first postprocessing refusal](weather-phase-post-first-refusal.json) and helper
remain, and the [1.0.1 adapter](check_weather_phase_fnd_v1_0_1.py) correctly checks
list-valued validator errors. No scientific code or result changed.

Native 22-test suites pass in both runtimes; the native verifier replays 1,296
rows and independently accounts 31,104 intervals. Native report replay and 26
FND envelopes with their bundle pass. An old contracts CLI rewrote its dated
receipt with identical bytes; the [metadata repair](weather-phase-metadata-repair.json)
records restoration of this task's timestamp change. Earlier main-v1, rejected
surrogate, comfort correction, pilot source-hash refusal and all first outcomes
remain preserved. The [verification receipt](weather-phase-verification.json)
records complete source and workspace preservation.

The certificate assumes the unique bounded response from the infinite past.
An unknown initial error contributes an additional decaying transient. Weather
and compressor periods can differ, so finite-cycle initial and terminal
inventory need not match. Long-run mean temperature and heat do not establish
finite-horizon service equivalence. Variable COP, startup dynamics, sensor error,
humidity, defrost, multi-zone behavior and measured parameters remain open.
No new electrical savings, annual efficiency, EN05/EN03 offer, extra asset
capacity or operating authority follows.

Storage Guard remains below its reserve. Only bounded in-place stdlib work was
performed; no installs, source copies, fresh-install proof, hardware, publication
or recovered-laptop merge occurred. The wider research goal remains active.
