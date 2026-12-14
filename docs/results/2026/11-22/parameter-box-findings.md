# All-future comfort under constant C/H boxes

The first complete study and separate audit extend the same repeated RC
plant to closed constant-parameter uncertainty boxes. Among 396 box roles
from the 22 nominally admitted cases, 218 certify every parameter member,
88 have a legal conductance member whose periodic mean contradicts comfort,
and 90 remain unresolved. All 302 old nominal violations remain and refute
each containing box through the nominal member: 5,436 retained projections.
The full cohort is 324 cases and 5,832 box roles.

Every nominally admitted case certifies joint +/-0.1% capacitance and
conductance uncertainty within this authored model. Twenty also certify
conductance-only +/-1%. No physical parameter uncertainty is identified.

## Registered box results

Each cell lists certified / mean-refuted / unresolved counts among the
same 22 nominally admitted cases. Every cell separately retains the other
302 nominal-member refutations; they are not independent new observations.

| Relative half-width | Percent | Capacitance only | Conductance only | Joint C/H |
| --- | --- | --- | --- | --- |
| 0 | 0% | 22 / 0 / 0 | 22 / 0 / 0 | 22 / 0 / 0 |
| 1/10000 | 0.01% | 22 / 0 / 0 | 22 / 0 / 0 | 22 / 0 / 0 |
| 1/1000 | 0.1% | 22 / 0 / 0 | 22 / 0 / 0 | 22 / 0 / 0 |
| 1/100 | 1% | 0 / 0 / 22 | 20 / 0 / 2 | 0 / 0 / 22 |
| 1/10 | 10% | 0 / 0 / 22 | 0 / 22 / 0 | 0 / 22 / 0 |
| 1/4 | 25% | 0 / 0 / 22 | 0 / 22 / 0 | 0 / 22 / 0 |

The exact sufficient radii vary across cases. These outward ranges are
minima/maxima of the sufficient test, expressed in percent; they are not
uncertainty intervals or maximal actual model tolerances.

| Sufficient radius | Percent range across 22 cases |
| --- | --- |
| Capacitance only | [0.196147, 0.457352] |
| Conductance only | [0.902983, 4.069437] |
| Common C/H | [0.174803, 0.411144] |

The certificate covers every original independent initial temperature and
one unknown fixed weather phase, for all future times, with the same repeated
heat tape. Commanded repeat-dwell labels remain unchanged. All 218 thermal
certificates also retain commanded dwell; no real actuator behavior follows.

## Closed sufficient frontier and separate obstructions

The [derivation](../../../../successors/parameter-box-v1/reference.md)
represents parameter mismatch exactly as nominal net heat. For relative
half-widths c,h, a whole-box residual bound is

    Deff=[(c+h)H0 M+c Fmax]/(1-c).

Here M bounds outdoor-to-comfort separation and Fmax bounds the unchanged
useful heat plus internal gain. The accepted net-heat lower D gives the
closed sufficient frontier (Fmax+H0 M+D)c+(H0 M)h<=D. A projected-state
extension bounds the residual globally before invoking comfort, avoiding
a circular assumption about the actual state. Equality is included. This
projection is a mathematical proof device, not a new feedback controller.

A positive constant actual plant has a unique attracting 48-hour periodic
response with mean air+Fmean/H1. The mean is independent of capacitance
and fixed weather phase. A strict mean outside comfort at a legal H endpoint
refutes the universal box. Each of the 88 obstructions retains its actual
constant C/H member and strict mean margin. Eventual finite violation is
proved; no particular phase, point, first time or simulated trajectory is
claimed. Equality of the mean with a comfort bound is not a refutation.

All 27 actual truncated tapes are reconstructed, including 2,624 holds.
The accepted on-hours agree exactly with independent alternating-hold sums.
The ideal infinite-cycle duty is not substituted for the mean of the real
48-hour tape. Larger capacitance-only boxes can remain unresolved by these
two arguments; this does not make them physically impossible or certify them.

## Verification and preservation

First capture/audit and both complete Python 3.11.16/3.12.14 replays agree.
Twenty-four T1/T2 controls pass per runtime, including a worked closed-frontier
equality, global residual extension, truncated tape and strict mean boundary.
The secondary uses four-corner convexity rather than the primary collapsed
coefficient formula. It rebuilds 22 frontiers, 396 new box residual bounds,
all 324 case joins and 5,832 statuses without importing the primary kernel,
source or study. Fraction, strict source I/O, metadata counting, parent
data and the written argument are shared. Old continuous covers are accepted
pinned premises, not new cover executions. Independent formal/human proof
review is not established.

Thirty-two complete scientific reconstructions refuse altered parameters,
means, frontiers, source joins and unsupported claims. Ten derived FND
artifacts pass with 30 generic and three graph refusals. Four exact tables
retain 6,205 rows and 120,613 cells. Six native commands preserve 22 units
per runtime, 1,296 main attempts, 862 feasible/434 infeasible outcomes,
31,104 Decimal intervals and 26 FND envelopes. The historical contracts
receipt is preserved while its exact regenerated bytes are captured separately.

Scientific identities:

- Freeze: 191793d49695d777661b3a9a4794b2d81c905c84a514d42958a7a0e7c1446125
- Study: 272055e4420d16b2fade336c3e6be6043d591addfbbf5b81a0d19fc5040cd779
- Audit: c8b20abd6a5702c1e614ffafa4228d3542db8c41544817d35194af7b7770224b

The [owner receipt](parameter-box-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-22/parameter-box-verification.json)
record earlier-file and portfolio preservation.

## Remaining limits

Ninety box roles remain unresolved. Actual maximal tolerances, physical
calibration, drift, variable-capacity stored-energy terms, changed delivered
heat/COP, humidity/ventilation/defrost, electrical savings, equipment service
and consumer admission remain open. Source empirical HOLDs remain.
Storage Guard failed near 1.9 GiB free against 34 GiB required. No installation,
environment, source-tree copy, storage exception, fresh export/install,
publication, physical operation or recovered-laptop merge was performed.
