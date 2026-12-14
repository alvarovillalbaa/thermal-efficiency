# EN-04: compressor cycles, dwell and hidden electrical peaks

A constant-forcing compressor-cycle study retains27minimum-on/off cases:
14are feasible and13are excluded by continuous comfort within the declared
one-on/one-off periodic family. The108startup-energy comparisons retain56
available ledgers and52explicit unavailable slots. Lower mean electrical input
does not establish instantaneous cap compliance:48feasible witnesses pass the
modulator's mean-power cap while exceeding that same cap instantaneously.

Read the locally frozen [protocol](../../../../successors/compressor-cycle-v1/protocol.json),
[inputs](../../../../successors/compressor-cycle-v1/inputs.json),
[derivation](../../../../successors/compressor-cycle-v1/reference.md) and
[source bindings](../../../../successors/compressor-cycle-v1/source-binding.json).
The existing source RC/COP/auxiliary values are retained. The new dwell limits,
constant forcing and startup losses are authored sensitivity assumptions.
[EnergyPlus26.2](https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/coils.html#single-speed-electric-heat-pump-dx-air-heating-coil)
treats cycling as a distinct part-load concern;no fitted curve or measured
startup/dwell coefficient is imported from it.

## Continuous thermal service

The zone hasC=5kWh/K,H=0.2kW/K,internal gain0.5kW and a19.5–20.5Cband.
Its useful heat is either16kW or zero. Three constant outdoor temperatures
use the existing35Csupply COP map. Matching the modulator's mean temperature
20C and useful heat fixes duties11/32,7/32and3/32at-10,0and10C respectively.

For each forcing,exact periodic minimum temperature decreases and maximum
temperature increases with period. Thus the comfort limit is a continuous
maximum period,not a sampled scheduling result. Minimum on/off times imply
Lmin=max(t_on_min/d,t_off_min/(1-d));a comfort failure there excludes every
longer period in this cycle family. It does not prove physical impossibility
for other amplitudes,irregular switching or another plant.

| Outdoor C | Comfort period limit h, outward | Feasible dwell cases | Excluded dwell cases | Break-even startup kWh, outward |
|---|---|---|---|---|
| -10 | [1.381384, 1.381386] | 4 | 5 | [0.181306, 0.181307] |
| 0 | [1.816337, 1.816339] | 4 | 5 | [0.283802, 0.283803] |
| 10 | [3.608202, 3.608204] | 6 | 3 | [0.653986, 0.653987] |

Display bounds round outward to six decimals. Exact brackets are narrower than
1e-6h and remain in the [profile table](compressor-cycle-profiles.csv).
The [dwell table](compressor-cycle-dwell.csv) retains every case,minimum-period
temperature enclosure and feasible witness. For example,at-10C a1hminimum-on
constraint requires at least32/11h,which exceeds the entire comfort-limit
bracket. It remains an excluded case rather than an energy-saving candidate.

The periodic trajectory has a unique upward crossing of20C. Choosing that
crossing as the period origin gives the same initial and terminal temperature
as the constant20Cmodulator. Both deliver the same useful heat over the same
period and have zero net zone-inventory change. This is an analytical phase
construction with exact periodic integrals,not a snapped finite trajectory,
executed physical command or real warm-up procedure.

## Startup energy and average versus instantaneous power

The source0.02kWcontrols operate continuously;0.20kWactive auxiliaries operate
only during heat delivery. Added startup cards are0,0.01,0.1and0.5kWh per cycle,
spread over the first minute of each on phase and dissipated outside the useful
zone. Full useful heat is assumed immediately available. These are stress
assumptions,not identified compressor transients or typical equipment values.

At positive startup energy,the least mean electrical input in an admitted
family occurs at its largest comfort-admissible period. With zero startup
energy the mean input is flat over all admitted periods. Bounds for the
maximum period propagate to electrical input and the startup break-even value.
Each accepted case also retains an actual rational-period feasible witness,
whose mean input is within2.5e-7kW of its bounded optimum.

Among56available comparisons,48have lower mean input than the modulator and8
have higher input;none are unresolved. The0.5kWhstartup stress reverses the
comparison in the-10Cand0Cprofiles. All52slots associated with excluded dwell
cases remain unavailable:they acquire no optimal input or invented savings.
The [startup table](compressor-cycle-startup.csv) retains all108slots.

As an explanatory example selected after capture,the10Cprofile with zero added
startup loss has a modulator input/cap of0.661176471kW. Its cycle averages
0.479926471kW but reaches4.925882353kW during the on phase. The48mean-cap passes
therefore coexist with48instantaneous-cap failures. All56available cycles
exceed their matched modulator's instantaneous cap,including the8that already
fail its mean cap. This does not include measured inrush or establish a real
feeder rating. Lower modeled input comes from duty-dependent auxiliary use
under these assumptions;it is not evidence of improved measured compressor COP.

## Verification and limits

The primary implementation uses exact rational positive Taylor sums and
geometric remainder bounds. A separate implementation imports no primary
physics code and uses alternating degree80/81Taylor polynomials with Lagrange
remainder signs. All87period-search queries and41additional dwell/witness
queries pass independent rational and Decimal100temperature checks;all3
independently solved period roots lie inside the stored brackets. All108
startup slots,56component-energy ledgers and analytic inventory conditions
are independently checked. This is a conditional mathematical argument with
verified hypotheses,not a formal proof assistant or empirical confidence bound.

Both phases replay byte-for-byte in Python3.11and3.12,four phase replays total.
The27focused controls pass in each runtime. Twelve specific complete-report
corruptions are refused;five new FND-01envelopes and15tamper refusals pass.
Native22-test suites pass in both runtimes;the native main verifier replays
all1296rows and checks31104intervals,retaining862feasible/434infeasible outcomes.
Its CLI was replaced by a call to the same verification entry function solely
to preserve the original dated receipt. Native report replay and26existing
FND envelopes plus their linked bundle also pass.

The [first development refusal](compressor-cycle-development-first-refusal.json)
records an unsupported exponential argument in a separate T2test fixture;
only that unfrozen fixture changed before registration. The scientific matrix,
arithmetic domain and first complete results did not change. Earlier main-v1,
failed surrogate,comfort correction and historical pilot source-hash refusal
remain intact;archived-source pilot replay was not attempted.

The [verification receipt](compressor-cycle-verification.json) records source
and workspace preservation. The alternative cards describe one hypothetical
asset,not additive flexibility capacity. No new EN05/EN03offer is admitted.
Measured dwell limits,startup energy,modulation/COP dependence,cycling wear,
defrost,humidity,within-cycle weather,sensing and field validation remain open.
This periodic-family result does not certify a changing-weather controller or
annual efficiency. It grants no physical operating authority.

Storage Guard still blocks installations and copied source-export/fresh-install
proof. Only existing stdlib runtimes and small in-place evidence were used;
no environment,build,database,hardware,publication or recovered-laptop merge
was created. The wider research goal remains active.
