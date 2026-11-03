# EN-04: matched-service thermal architecture and control study

Last updated: 2026-11-04

The delivered SDK answers a bounded **synthetic simulation** question: how do
heat recovery, a 6 kWh thermal store and control policy change electricity and
cost when useful thermal service and endpoint energy are held fixed? It covers
building heating, building cooling and a 60/45°C process loop with simultaneous
7/12°C cooling. No equipment, weather or process measurements were acquired.

## Method and evidence

The [physical boundary](../docs/references/model.md),
[rights/catalog](../data/manifests/catalog.json) and
[frozen main protocol](../experiments/main-protocol.json) define the equations,
validity domains, auxiliary and backup loads, initialization, forecast vintages,
service limits and intertemporal storage constraints. The baseline is a bounded
heat-pump plant with a rule tuned on pilot cases; predictive control uses finite
storage-state dynamic programming. Hardware and control are crossed factors.
Cost is the controller objective, while energy and emissions remain separate.

Pilot v1 contains 24 comparisons. Rule tuning retained 54 candidates and 54
reference evaluations; the selected threshold is 0.36 EUR/kWh and charging power
1 kW. Main v2 contains **1296 scheduled and attempted runs, zero unattempted and
zero simulator errors**: three use cases × three regimes × three joint assumed
parameter/forcing corners × six disturbance conditions × four architectures ×
two controllers. Main world IDs 1..3 and dates are disjoint from pilot world 0.
All 216 nominal attempts are feasible. Across all stresses, 862 attempts are
feasible and 434 have service/terminal violations. These are synthetic model
outcomes, not a physical failure probability.

Main v1 reused three pilot cases; its outcomes and original source are retained.
V2 corrects that overlap without changing controller tuning or thresholds.
[Deviations](../docs/references/deviations.md) distinguish the original pilot,
the invalid evaluation overlap and the authoritative corrected release.
No external preregistration or independent human research review is claimed;
the user deferred the latter.

## Results

The complete [comparison table](comparison.csv), [machine-readable analysis](comparison.json)
and [figure](cost-energy.svg) preserve every registered contrast. Each primary
comparison has nine matched nominal day blocks per use case. Service mismatches
would suppress the effect estimate, rather than count unmet demand as savings.

| Question | Conditional main-v2 result |
|---|---|
| H1: recovery versus reference electricity | Process: mean −10.84%, range −11.92% to −9.91%; heating/cooling alone: zero recovery benefit |
| H1: store versus reference electricity, tuned rule | Heating +1.27%, cooling +0.17%, process +0.84%; the store is not an energy-efficiency improvement in these cases |
| H2: predictive versus tuned rule cost, same storage hardware | Heating +0.98%, cooling +1.87%, process −0.177%; the grid-restricted predictive policy loses to the tuned rule for both building cases |
| H2: predictive versus rule electricity on that hardware | Heating +0.25%, cooling +1.03%, process −0.22%; cost and energy effects remain separately reported |
| H3: held-out one-node surrogate | One-step RMSE 0.069°C passes, heat-equivalent MAE 0.343 kW passes, full rollout maximum 3.979°C fails the 0.25°C threshold; rejected for control |

The recovery model raises cooling compressor input at the process hot-loop
temperature and accounts for the remaining condenser rejection. Its recovered
heat is an internal transfer, not a second energy input. Separate seasonal
heating and cooling COPs divide integrated useful service by the **same complete
system electrical denominator**; neither is an average of instantaneous COPs.

The predictive controller's 1 kWh state grid restricts its actions, while the
tuned rule can select continuous store states. This is a declared policy
comparison and a credible adverse H2 result, not proof that predictive control
in general is worse. A smaller grid or different optimizer requires a newly
frozen study; it was not tuned after seeing these outcomes.

## Failure and uncertainty analysis

| Disturbance | Feasible / attempted | Retained diagnosis |
|---|---:|---|
| Nominal | 216/216 | Matched service and endpoints |
| Demand spike | 96/216 | 120 infeasible; 144 domain-rejected intervals and 36 predictive-planning fallbacks |
| Sensor bias | 72/216 | 144 building service failures; this sensor fault does not affect the exogenous process-demand loop |
| Map efficiency error | 216/216 | Electricity changes; heat-rate capacity is unchanged by this particular disturbance |
| One-interval actuator delay | 46/216 | 170 service failures; bounded backup can maintain some heating cases |
| Forecast bias | 216/216 | Feedback preserves service within these modeled disturbances; no broader forecast robustness claim |

Whole-day block resampling preserves within-day autocorrelation. Its bands in
the JSON analysis describe reweighting of nine **designed** cases, not climate,
site or process confidence intervals. The three joint corners correlate envelope
loss, capacitance and forcing by construction. Replaying identical deterministic
trajectories adds zero independent evidence. No empirical sample-size/power or
operational reliability claim is possible from this design.

Map-error sensitivity is a declared 20% compressor-efficiency perturbation.
That uncertainty and the rejected surrogate's dynamic discrepancy exceed the
proposed 5% practically interesting architecture effect. The synthetic process
recovery result therefore leaves empirical benefit **unresolved**. Equipment-map
errors, building dynamics and measurement uncertainty must be calibrated against
permitted observations before a real comparison can claim sufficient accuracy.

Independent decimal accounting recomputes all **31,104 intervals**; the largest
normalized residual is 9.85e-16, below the proposed 0.001 numerical threshold.
The exact RC solution passes an analytical reference and interval subdivision;
the two-node teacher's 60/120-substep comparison differs by at most 0.000307°C.
These establish numerical verification, not physical validation. Local timings
and CPU/wall resource diagnostics are in the verification receipt; CPU energy
was not instrumented. Provider calls and purchased spend are zero.

## Reusable outputs and applicability

The SDK exposes simulate, surrogate fitting and full-trajectory envelope export.
Three reusable envelopes contain source hashes, initial state, equipment domain,
useful-service requirements, terminal recovery, control ownership and witness
trajectories. Consumers must call the trajectory validator; combining independent
interval bounds cannot prove dynamic feasibility. FND-01 envelopes bind raw
payloads, semantic input manifests, arm configurations, protocol and environment.
No downstream EN-05/EN-03 controller or service is imported.

The [model cards](model-cards.md) record the fitted model's rejection and each
component's intended use. Humidity, ventilation, frost/defrost dynamics, product
quality, uncertain occupant behavior, equipment aging and physical commissioning
are outside these models. An occupied building or industrial process cannot be
operated from this hypothetical envelope. The next scientific step is acquiring
rights-cleared maps and independent building/process traces, with chronological
site/regime holdout and decision-sensitive error thresholds fixed before fitting.

Local exact replay and a Gitless, network-disabled source export are distinct
from fresh installation, hosted CI, human research review and empirical validation.
Current checks/publication are recorded in `docs/release-status.json`.
