# All-future net-heat robustness of the unchanged RC tapes

Version `en04/heat-disturbance/1.0.0`, 2026-11-22. The whole portfolio goal
remains active. All 324 source roles, 27 finite heat tapes and 108 weather
roles remain. No plant, tape, nominal phase or initial band is retuned.
These are reused authored cases, not independent physical trials.

The [derivation](../../../../successors/heat-disturbance-v1/reference.md)
adds any measurable net heat d(t), |d(t)|<=D, to the same scalar thermal model.
The perturbation need not repeat, follow a probability distribution or be
observed by a controller. Positive convolution proves the exact extrema

    DeltaT(t)=+/-D/H*(1-exp(-t/tau)),       tau=C/H.

They are attained by d(t)=+D and d(t)=-D. Universal arbitrary-input comfort
is therefore equivalent to comfort for these two constant extremes. Their
first-horizon response starts at zero; only their periodic limits shift by
+/-D/H. The old affine-contraction/convexity identity then reduces all future
times to the first 48 hours and the periodic limit for each constant extreme.
The actual perturbation need not share that periodicity.

For each of the 22 nominally admitted roles, the admissible D set is a closed
interval [0,Dstar]. The other 302 roles already violate at D=0; their feasible
nonnegative set is empty, rather than an admitted zero-radius point. Complete
continuous covers enclose every admitted Dstar within 1e-4 kW, or 0.1 W.
The widest exact enclosure is below 0.1 W; none exhausts the registered cover
cap. This resolution is numerical, not a measured uncertainty interval.

The table gives all 22 radius enclosures in W, rounded outward to six decimals.
The support column names the selected upper support; it does not assert a
unique active constraint or an exact numerical radius.

| Source case ID | Dstar enclosure, W | Selected upper support |
| --- | --- | --- |
| air_-10-on1/20-off1/20:A:0:rho:0 | [89.496824, 89.496825] | PERIODIC_LIMIT |
| air_-10-on1/20-off1/20:A:0:rho:1/10 | [89.496824, 89.496825] | PERIODIC_LIMIT |
| air_-10-on1/20-off1/20:A:0:rho:1/4 | [89.496824, 89.496825] | PERIODIC_LIMIT |
| air_-10-on1/20-off1/20:A:1:rho:0 | [59.289626, 59.289627] | PERIODIC_LIMIT |
| air_-10-on1/20-off1/20:A:1:rho:1/10 | [56.887966, 56.982533] | FINITE_POINT |
| air_0-on1/20-off1/20:A:0:rho:0 | [87.489300, 87.489301] | PERIODIC_LIMIT |
| air_0-on1/20-off1/20:A:0:rho:1/10 | [87.489300, 87.489301] | PERIODIC_LIMIT |
| air_0-on1/20-off1/20:A:0:rho:1/4 | [87.489300, 87.489301] | PERIODIC_LIMIT |
| air_0-on1/20-off1/20:A:1:rho:0 | [57.282101, 57.282102] | PERIODIC_LIMIT |
| air_0-on1/20-off1/20:A:1:rho:1/10 | [48.188630, 48.286366] | FINITE_POINT |
| air_0-on1/20-off1/2:A:0:rho:0 | [64.916328, 64.916329] | PERIODIC_LIMIT |
| air_0-on1/20-off1/2:A:0:rho:1/10 | [64.916328, 64.916329] | PERIODIC_LIMIT |
| air_10-on1/20-off1/20:A:0:rho:0 | [85.458158, 85.458159] | PERIODIC_LIMIT |
| air_10-on1/20-off1/20:A:0:rho:1/10 | [85.458158, 85.458159] | PERIODIC_LIMIT |
| air_10-on1/20-off1/20:A:0:rho:1/4 | [85.458158, 85.458159] | PERIODIC_LIMIT |
| air_10-on1/20-off1/20:A:1:rho:0 | [55.250959, 55.250960] | PERIODIC_LIMIT |
| air_10-on1/20-off1/20:A:1:rho:1/10 | [39.210856, 39.310669] | FINITE_POINT |
| air_10-on1/20-off1/2:A:0:rho:0 | [84.955224, 84.955225] | PERIODIC_LIMIT |
| air_10-on1/20-off1/2:A:0:rho:1/10 | [84.955224, 84.955225] | PERIODIC_LIMIT |
| air_10-on1/20-off1/2:A:0:rho:1/4 | [84.955224, 84.955225] | PERIODIC_LIMIT |
| air_10-on1/20-off1/2:A:1:rho:0 | [54.748025, 54.748026] | PERIODIC_LIMIT |
| air_10-on1/20-off1/2:A:1:rho:1/10 | [36.948201, 37.028900] | FINITE_POINT |

The posthoc common maximal budget across these 22 nominally admitted roles
is enclosed by [36.948201,37.028900] W. Repeated values across initial bands
reuse the same model and are not additional independent evidence. Eighteen
selected supports are periodic. In the other four, the finite-point upper
is strictly below the periodic-only lower: initialization imposes a tighter
tolerance than a steady-state-only calculation would allow.

The four unchanged declared heat budgets retain all 1,296 case/budget roles:

| Net-heat budget, W | Arbitrary disturbance certified for all time | Refuted by old zero disturbance | Refuted by a constant disturbance |
| --- | --- | --- | --- |
| 0 | 22 | 302 | 0 |
| 1 | 22 | 302 | 0 |
| 10 | 22 | 302 | 0 |
| 100 | 0 | 302 | 22 |

There are 66 thermal/dwell joint certificates because the 22 source tapes
already passed the independent commanded-dwell test. Net-heat disturbance
does not change their switches. No actual compressor reliability or electrical
power feasibility follows. A negative disturbance may represent extra heat
loss; it is not a new negative heater command.

An upper support U proves Dstar<=U. It does not establish that D=U violates
closed comfort. Every admitted role stores a strictly excluded probe U+0.1 W.
Four probes use a finite initial-band endpoint and a single fixed phase;
18 use one periodic endpoint, initial offset zero and a finite contraction
count. Their constant disturbances are admissible members of the broad input
class. These are sufficient finite violations, not first/minimum violation times.
Budgets at or below the certified lower pass; an interior bracket budget would
remain unresolved. No registered budget falls inside a final bracket here.

Both complete Python 3.11.16/3.12.14 study/audit replays match canonical bytes.
The primary uses inherited 64-bit positive-series/40-bit envelope primitives;
the independent audit uses the separate 96-bit alternating/half-angle family,
direct periodic propagation and literal complete time partitions. It rebuilds
all 7,470 old first-horizon leaves/302 old witnesses, 2,651 old periodic
endpoints and 7,542 new radius leaves, then checks all 324 radii, 22 strict
excluded probes and 1,296 budget roles. Adaptive discovery is not rerun by
the auditor. Source, Fraction and the written ODE/robustness theorem remain
shared; no formal proof assistant or independent physical validation is asserted.

Thirty-two controls per runtime pass. The first unfrozen JSON control had a
bad file input; its failed receipt and exact test source remain in the
[development note](heat-disturbance-development-note.md). The correction changed
no numerical algorithm, input, budget, tolerance or frozen scientific outcome.
Twenty-nine actual domain-audit refusals reuse the verified source and numeric
cache transparently. Eight derived FND artifacts pass 24 hash/producer/unit
refusals and three source-graph/evidence-class refusals. Three complete CSV
tables retain 9,162 rows and 54,234 cells. Six native checks retain 22 tests
per runtime, 1,296 main rows/862 feasible/434 infeasible, 31,104 independent
Decimal intervals and 26 FND records. The rejected surrogate, historical pilot
source-hash refusal and every earlier first outcome remain unchanged.

The [MIT integrating-factor page](https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/ec99d6c64d562537e7d01708f075f1ae_MIT18_03SCF11_rec_04s5.pdf)
provides mathematical context only. All source equipment maps, initial bands
and disturbance budgets remain authored. Fixed C,H and nominal forcing are
essential. Additive net-heat tolerance does not establish plant-parameter drift,
humidity, infiltration, defrost, delay, measured error distributions, physical
warm-up, feedback, COP/electricity saving or a downstream electrical offer.
Physical transfer needs supported plant parameters and compatible useful-heat,
gain, weather, initial-state and clock error bounds. Existing empirical HOLDs
and native/consumer admission gates remain open.

Storage Guard fails without an exception. New evidence is capped at 24 MiB;
old bodies are reused in place. No environment, dependency, worktree, database,
empirical acquisition, source-tree copy, hardware, publication or recovered-
laptop merge. Source export/fresh installation remain pending.

Canonical [study](../../../../successors/heat-disturbance-v1/results/study.json),
[audit](../../../../successors/heat-disturbance-v1/results/audit.json),
[analysis](heat-disturbance-analysis.json), [owner receipt](heat-disturbance-verification.json)
and [workspace receipt](../../../../../docs/results/2026/11-22/heat-disturbance-verification.json).
