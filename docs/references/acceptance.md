# EN-04 development acceptance map

Last updated: 2026-11-04

The requested development release is an offline, explicitly synthetic simulation
SDK and research report. Scientific validity for measured equipment remains a
separate evidence requirement, not a result inferred from the software checks.

| Spec requirement | Authoritative evidence |
|---|---|
| T01 service, low-temperature and control-volume boundary | `model.md`, main protocol; 20/24°C building targets, 60/45°C process and separate cooling service; no product-quality inference |
| T02 maps, rights, sources and domains | `data/manifests/catalog.json`, bounded EquipmentMap, `docs/provenance/source-notes.md`; all numbers invented and instrumentation absent |
| T03 baseline, tuned rule and state accounting | model.py, 22 T2 unit tests, 24-row pilot, 54-candidate tuning ledger; auxiliary/backup electricity, identical initial state and terminal obligations |
| Heating/cooling/process and three regimes | Frozen main-v2 1296 attempts; 27 nominal whole-day blocks across all use cases; world IDs/date disjoint from pilot |
| Physical conservation ≤0.1% and domain rejection | Independent Decimal recomputation of 31,104 intervals; normalized maximum 9.85e-16; map/flow/action/time/state rejection and bounded fallback |
| Higher-fidelity selected cases | Separately coded two-node teacher; numerical step-size check; no EnergyPlus/BOPTEST or physical-validation claim |
| T04 calibration, holdout and error thresholds | Surrogate protocol freeze before fit, separate chronological whole groups, source IDs/valid domain, one-step/rollout/heat sensitivity thresholds; failed surrogate retained and rejected |
| T05 hardware/control factorial and matching service | Four architectures × two controllers; both paired arms feasible and matching delivered heating/cooling; 30 registered contrasts and complete failure ledger |
| Faults and metrics | Demand spikes, sensor bias, map error, delay, forecast error; complete electricity, heat/cool, peak, comfort, shortfall, recovery, cycling, cost/emissions and local computation diagnostics; defrost unmodeled |
| Uncertainty and adverse outcomes | Joint assumed corners, whole-day resampling, zero measured independent units, explicit negative H2/H3, empirical 5% improvement unresolved |
| T06 thermal envelopes and thesis | Three initial-conditioned trajectory envelopes with terminal/service constraints; trajectory validator and tamper tests; thesis/model cards/table/figure |
| Named APIs and interchange | simulate, fit_surrogate, export_flexibility; typed plant/scenario and named action/trace/envelope payloads, JSON CLI and two domain schemas |
| FND-01 compatibility and lineage | 26 validated current envelopes plus linked bundle, raw-byte payload/semantic-input hashes, protocol/environment/arm bindings and tamper rejection |
| Frozen execution and reproducibility | Git commits precede pilot/calibration/main outcomes; main-v1 preserved, main-v2 corrected; exact replay and Gitless/network-disabled source export |
| G0–G5 simulation development | Scope, rights, baseline, pilot, freezes, complete results, verification, thesis and exchange; human research review deferred by user |
| Empirical validation / G6 | Not established: no measured maps/site/process data, physical commissioning, provider/actuator, deployment or operating authority |

See `docs/results/2026/11-04/` for actual check receipts and
`docs/release-status.json` for publication status. Source export is not a fresh
installation or hosted CI. No dependency, CI or infrastructure change is required.
