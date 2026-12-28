# Finite initialization changes the inherited comfort guarantee

The [finite-start successor](../../../../successors/finite-start-v1/README.md)
certifies 22 of 324 authored combinations for the complete first 48 hours.
The other 302 retain a strictly violating point; none is unresolved. Five
cycles pass with exact 20°C initialization and no outdoor oscillation, compared
with 14 in the parent's bounded steady response. This prescribed full-on start
is a different initialization/control-phase scenario, not a correction of the
earlier steady-state result or evidence of real equipment startup behavior.

The [protocol](../../../../successors/finite-start-v1/protocol.json),
[inputs](../../../../successors/finite-start-v1/inputs.json),
[derivation](../../../../successors/finite-start-v1/reference.md) and source/code
were frozen locally before the first complete matrix. Earlier source outcomes
were already exposed; there is no empirical holdout or external registration.
The original C=5 kWh/K, H=0.2 kW/K, full useful heat 16 kW, three mean outdoor
temperatures, comfort band 19.5–20.5°C, duties and 27 minimum-period dwell pairs
remain unchanged. The 108 parent amplitude/dwell cases are crossed with initial
half-widths 0, 0.1 and 0.25 K around 20°C. Initial sets and weather are authored
stress scenarios, not measured distributions or independent physical replicates.

## Continuous finite-start statement

With tau=C/H and beta=2*pi*tau/24, the exact zero-initial-condition weather
radius at time t is

```
R(t)=A/sqrt(1+beta^2)*sqrt(1+exp(-2*t/tau)-2*exp(-t/tau)*cos(2*pi*t/24)).
```

If N(t) is the constant-mean held-heat response from 20°C, the sharp envelope
over the declared initial band and phase is N(t) +/- rho*exp(-t/tau) +/- R(t).
R(0)=0 preserves the actual initial band independently of phase. One fixed
phase applies to each realization; the phases attaining extrema at different
times can differ. Universal comfort follows from the envelope at every time.
A single point outside therefore proves that some fixed phase and initial
endpoint fail, without implying that every phase fails.

Within each hold, nominal temperature is monotone. Endpoint ranges, exponential
bounds and exact cosine critical times enclose the whole hold. All 22 accepted
cases have complete continuous covers: 7,470 leaves over 7,470 scheduled holds;
none needs further subdivision in this matrix. These are interval certificates,
not maxima taken from a sampled time grid. The 302 failed cases instead retain
a point witness; no full-horizon extremum is claimed for them. The
[case table](finite-start-cases.csv) retains every status and denominator.

| Outdoor amplitude K | Initial half-width K | Cases | Certified first 48 h | Violation witness | Unresolved | Steady feasible, start violates |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 27 | 5 | 22 | 0 | 9 |
| 0 | 1/10 | 27 | 5 | 22 | 0 | 9 |
| 0 | 1/4 | 27 | 4 | 23 | 0 | 10 |
| 1 | 0 | 27 | 4 | 23 | 0 | 7 |
| 1 | 1/10 | 27 | 4 | 23 | 0 | 7 |
| 1 | 1/4 | 27 | 0 | 27 | 0 | 11 |
| 3 | 0 | 27 | 0 | 27 | 0 | 0 |
| 3 | 1/10 | 27 | 0 | 27 | 0 | 0 |
| 3 | 1/4 | 27 | 0 | 27 | 0 | 0 |
| 5 | 0 | 27 | 0 | 27 | 0 | 0 |
| 5 | 1/10 | 27 | 0 | 27 | 0 | 0 |
| 5 | 1/4 | 27 | 0 | 27 | 0 | 0 |

Across the three initial sets, 53 combinations that were feasible in the
parent steady calculation have a finite-start violation. None of the
steady-infeasible combinations gains a certificate in this 48-hour matrix.
These are overlapping stress sets, not 324 independent observations.

As a worked example selected after capture, the first source-ordered case with
zero weather amplitude, exact initialization and a lost steady certificate has
mean air -10°C, minimum on/off times 1/20 and 1/2 h, duty 11/32 and period
16/21 h. Full-on useful heating from 20°C reaches **[20.547129, 20.547130]°C**
at t=11/42 h, exceeding 20.5°C. The exact expression is
72.5 - 52.5*exp(-11/1050). The [analysis](finite-start-analysis.json) retains
exact rational bounds and the explicit example selection rule.

## Verification and boundaries

The independent audit imports neither primary kernel nor study. It uses
alternating negative exponential polynomials, a different pi identity,
half-angle sine bounds, independently indexed holds and literal binary-tree
partitions. It rebuilds all 7,470 continuous leaves, 302 violation points,
324 cases and 12 summaries. Both implementations share the written ODE and
phase-norm argument; this is not a formal proof assistant or physical validation.

Twenty-four authored analytic/domain/adversarial controls pass per existing
Python 3.11/3.12 runtime. Four exact study/audit phase replays, 12 complete-report
corruption refusals and five runtime readbacks pass. Five FND artifacts declare
absolute temperatures in degC, differences in K and the other physical units;
15 structured payload/producer/unit tamper cases are refused. No new observation
dataset or downstream offer is created. Three CSV tables match all 638 rows
and 6,746 cells. The [owner receipt](finite-start-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-19/finite-start-verification.json)
bind the science, source preservation and portfolio checks.

Native 22-test suites pass in both runtimes. The unchanged native verification
function replays 1,296 rows and independently accounts 31,104 intervals,
retaining 862 feasible and 434 infeasible outcomes. It is called directly so
its historical dated receipt is not overwritten. All old freezes, failed
versions, surrogate refusal and pilot source-hash refusal remain unchanged.

This test fixes Lmin and the on-at-zero schedule. Failure does not exclude
longer periods, another control phase, irregular switching or feedback. A
finite certificate does not establish infinite-time comfort or physical
warm-up. Variable COP, useful-heat startup response, sensing error, humidity,
defrost and multi-zone effects remain absent. Different terminal temperatures
carry different stored heat, so no matched-service electrical saving, annual
efficiency, additive capacity or EN05/EN03 admission follows.

Next: characterize actual initial/sensed state and supported time-varying
heat/COP/startup behavior, then compare finite service with matching terminal
inventory before downstream integration. Source export/fresh installation
remain storage-gated. No environment installation, publication, infrastructure,
hardware or recovered-laptop merge occurred. The full portfolio goal stays active.
