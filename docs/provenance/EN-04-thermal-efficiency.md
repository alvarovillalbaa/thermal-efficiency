# EN-04 — Efficient heating, cooling, and low-temperature process heat

| Field | Specification |
|---|---|
| Proposed repository | `thermal-efficiency` |
| Status | Research specification; proposed, unexecuted |
| Source intent | Efficient heating, cooling, and low-temperature process heat |
| Primary output | Thermal-system comparison simulator, calibrated surrogate models, and thesis |
| Required portfolio contract | FND-01 `research-contracts` schemas |
| Independent user | Building-energy or low-temperature process engineer |

## 1. Research question and interpretation

Which combinations of heat-pump configuration, heat recovery, storage, and control reduce energy input while delivering the same useful thermal service? The scope includes space heating/cooling and a bounded process-heat case. The study must isolate hardware changes from operating-policy changes and must not report reduced service as an efficiency improvement.

“Low-temperature” is a study boundary, not a universal industrial definition. A proposed first process case uses a supply requirement within **30–100°C**, with the exact setpoint and allowable variation selected from a supported equipment map before execution. This range is an assumption to constrain the study; it is not a claim that every modeled heat pump can serve every temperature in the range. Do not extrapolate a catalog curve to an unsupported temperature lift.

The source page includes a value “94” beside this topic without column definitions. It is retained as uninterpreted source metadata, not a scientific score, project priority, or performance target.

EnergyPlus documents heat-pump models whose outputs depend on inlet temperatures and flow conditions. BOPTEST provides building-control benchmarking metrics including energy, thermal discomfort, and computation time. These are candidate modeling and benchmarking references; they do not validate a particular future building, process model, or hardware choice. [E-S09](https://energyplus.readthedocs.io/en/v26.2.0/guides/engineering-reference/16.6-plant-loop-heat-pumps.html) [E-S10](https://ibpsa.github.io/project1-boptest/docs-design/core_kpi.html)

## 2. Hypotheses and service constraints

- **H1, architecture:** a feasible heat-recovery or heat-pump configuration reduces total electrical energy per delivered thermal service against a declared reference. A proposed **5% reduction** is the minimum practically interesting effect, not an expected result.
- **H2, control:** predictive control reduces the registered objective relative to a tuned rule-based controller on the same hardware, without violating thermal-service constraints. Energy, cost, and emissions are reported separately so load shifting cannot masquerade as an energy-efficiency gain.
- **H3, robustness:** a reduced-order surrogate retains sufficient accuracy for control on held-out weather and load regimes. Its acceptance threshold is chosen from downstream decision sensitivity before fitting, not from the residuals after the fact.

For buildings, thermal service includes occupied-zone temperature bounds, humidity/ventilation constraints where modeled, and declared occupancy schedules. For process heat, service includes delivered heat rate, supply/return temperature conditions, and allowable interruptions. Missing process-product quality models must be declared; maintaining a supply temperature alone does not establish finished-product quality.

Compare like-for-like service. If a candidate changes the comfort band, production throughput, or recovery time, present it as a separate scenario. Include an explicit infeasible status whenever a system cannot meet demand; do not let penalty weights quietly redefine acceptable comfort or production.

## 3. Physical model and architecture comparison

The minimum building model contains envelope thermal capacitance/conductance, internal gains, weather forcing, and a controllable heating/cooling plant. The process case contains a heat-demand profile, supply/return loop, heat exchanger or direct load, and optional thermal store. Use a simple reference model for analytical tests and a higher-fidelity simulator for selected cases. Calibration quality and model scope determine claim strength.

System energy includes compressor, pumps, fans, resistive backup, control auxiliaries, and storage losses within the declared boundary. Report heating and cooling delivered separately. For simultaneous heating and cooling, record recovered heat and avoid counting a single transfer twice as new input energy. State the thermodynamic control volume and sign convention in each interface.

The study's seasonal coefficient of performance is total useful delivered heat divided by total electrical input over the same period; the denominator includes registered auxiliaries and backup. Report cooling performance with its own numerator. Averages of instantaneous COP values are not a substitute for the ratio of integrated energies. Do not compare a compressor-only COP with a whole-system seasonal metric.

A proposed architecture set is: reference plant with rule-based control; the same hardware with predictive control; a heat-recovery variant; and a variant with thermal storage. Resistive heating can be an explanatory benchmark where relevant, but the strongest practical baseline must be a properly configured reference plant. Treat hardware and controller as crossed factors so an improved controller is not credited for a larger heat exchanger.

## 4. Interfaces and reusable outputs

| Artifact | Required fields and units |
|---|---|
| `ThermalScenario` | UTC interval bounds; weather °C and relevant humidity/radiation units; occupancy/process demand; thermal service limits; initial state; source IDs |
| `ThermalPlant` | Equipment maps and valid domain; rated heat rate kW; source/sink temperatures °C; flow kg/s; electrical auxiliaries kW; storage capacity kWh; loss parameters |
| `ThermalAction` | Setpoints; compressor/flow commands with bounds; storage charge/discharge requests; applicable interval and observation ID |
| `ThermalTrace` | Electrical power kW; useful heating/cooling kW; temperatures °C; flow kg/s; store energy kWh; comfort/process violations; fallback state |
| `ThermalEnvelope` | Feasible power/heat trajectories over a declared horizon; initial-state conditions; uncertainty; validity domain; energy/service obligations |

Power and heat rate are interval averages unless explicitly marked instantaneous. Integrate kW over hours to obtain kWh; temperature differences use K or numerically equivalent °C differences, while thermodynamic temperature ratios use K. Validate mapped equipment-domain bounds before calling interpolation. Flag any extrapolation and exclude it from a certified-feasibility interpretation.

APIs should support `simulate(plant, scenario, controller)`, `fit_surrogate(calibration_data, protocol)`, and `export_flexibility(state, horizon)`. Exporting a flexibility envelope is optional; the standalone simulator and comparison report do not require EN-03 or EN-05. Bundle one synthetic building fixture and one transparent process-demand fixture for offline use.

## 5. Data and validation design

Candidate evidence consists of documented equipment performance maps, public building benchmark cases, weather records, and measured heat/electrical traces where available. No customer data or instrumented process dataset is presumed to exist. Record map conditions, measurement uncertainty, sensor locations, sampling intervals, and licensing. Do not mix heat measurements at incompatible sides of a storage vessel or heat exchanger.

BOPTEST's documented API exposes test-case identity/version and input/output metadata, making it a candidate controlled benchmark interface. Pin the simulator version, test case, weather, and initialization procedure. [E-S11](https://ibpsa.github.io/project1-boptest/docs-userguide/api.html)

Separate calibration periods from evaluation periods with a causal chronology. Hold out a building/process operating regime where possible; a fitted model tested only on adjacent timesteps cannot support transfer claims. Use the same warm-up and initial-state distribution for all controllers. A preheated building or full thermal store at evaluation start carries stored energy that must be accounted for.

The proposed study covers heating, cooling, and a process-heat regime, with **three weather/load regimes per use case** where evidence supports them. These are coverage targets, not claims that nine independent measured datasets are available. Select actual cases before freezing the protocol. If process data are inadequate, label that branch an illustrative model study and preserve the stronger validation status of the building branch separately.

Run nominal, demand-spike, sensor-bias, map-error, defrost/backup-mode where represented, and actuator-delay scenarios. Do not claim frost behavior if the selected model omits it. Evaluate local physical simulation before connecting any AI supervisory decision arm. FND-02 is optional for bounded setpoint proposals; all actions pass deterministic operating-envelope checks.

## 6. Metrics, uncertainty, and study gates

Primary architecture metric: electrical kWh required to provide the registered useful thermal service. Primary controller metric: the preregistered objective under the same hardware and service constraints. Report heating/cooling kWh separately, peak electrical demand, comfort degree-hours, process shortfall kWh, recovery time, compressor cycling, and computation time. Include the fraction of attempted service that could not be delivered.

Proposed implementation gates are **0.1% normalized energy-balance residual** for idealized fixtures and complete rejection of commands outside declared equipment-domain bounds. Include thermal energy stored at both ends of the interval and modeled environmental exchange in the balance. These are numerical QA targets, not empirical equipment accuracy claims.

Physical-validation acceptance must be calibrated to the intended decision: map fit error, dynamic temperature error, and useful-heat error each receive an explicit threshold before model selection. If uncertainty in a candidate's estimated benefit is larger than the proposed 5% effect, report that the comparison is unresolved. Do not resolve uncertainty by excluding difficult operating periods after seeing the results.

Use paired periods and block-level resampling that preserves weather/load autocorrelation. Repetitions of an identical deterministic model are not independent experimental evidence. Propagate equipment-map and building-parameter uncertainty with declared joint assumptions. Report the influence of unmodeled occupancy, infiltration, and process dynamics. Generalization across climates or process types requires evidence from those settings.

**Completion gate:** reproducible architecture/control comparisons, a documented baseline, uncertainty and failure analysis, reusable thermal envelopes, and a thesis. Null or adverse efficiency effects satisfy completion if the study is well executed. A control policy that saves money while consuming more energy may be useful, but the report must name that tradeoff directly.

## 7. Reuse, product boundary, and repository

The independent output is a thermal-system evaluation SDK and model-card catalog. FND-01 supplies evidence/schema compatibility. EN-03 `energy-orchestration` consumes validated heat/electricity models; EN-05 `demand-flexibility` consumes dynamically feasible demand envelopes and service constraints. EN-02 can compare electrical storage against a thermal-storage scenario through an explicitly matched service boundary. AI-01 evaluates controller traces; AI-02 checks uncertainty and technical claims; AI-04 studies objective tradeoffs. Exchange artifacts rather than importing downstream controllers into the plant model.

Proposed layout: `src/thermal_efficiency/{plants,buildings,processes,controllers,surrogates,metrics}/`, `data/manifests/`, `configs/`, `tests/energy_balances/`, `experiments/`, `reports/`, and `thesis/`. Store calibrated models with validity domains and training-source identifiers. Keep any suggested equipment costs as versioned user inputs.

| Task | Deliverable | Acceptance evidence |
|---|---|---|
| EN-04-T01 | Service and system-boundary record | Building/process needs, heat accounting, and low-temperature scope fixed |
| EN-04-T02 | Evidence and performance-map catalog | Conditions, rights, instrumentation, and valid domains documented |
| EN-04-T03 | Physical baseline and tuned controller | Energy balance, warm-up, state, and limits verified |
| EN-04-T04 | Calibration/holdout and surrogate protocol | Intended-use thresholds and grouped separation registered |
| EN-04-T05 | Architecture/control factorial study | Matching service and full auxiliaries; uncertainty and failed cases retained |
| EN-04-T06 | Envelope export and thesis | Downstream validity conditions, limitations, and reproduction reviewed |

The release sequence is service definition, physical baseline, evidence sufficiency, frozen experiments, and reviewed outputs. Refrigerant selection, pressure-system construction, plant retrofits, occupied-building commissioning, and industrial deployment are outside this deliverable; this package specifies research and simulation work only.

## 8. Evidence register

Source intent: [Notion eng-research](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae), accessed 2026-10-28. E-S09–E-S11 were opened on that date. Source availability establishes suitable reference methods, not measured efficiency gains or deployment readiness.
