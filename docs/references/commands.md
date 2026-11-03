# SDK and reproduction commands

Last updated: 2026-11-04

Run from the repository root with Python 3.11+; 3.12.14 was verified. No package
installation, provider, database or sibling repository is needed for the SDK.

```sh
PYTHONPATH=src python3.12 -m thermal_efficiency demo
PYTHONPATH=src python3.12 -m thermal_efficiency simulate examples/process.json --controller predictive
PYTHONPATH=src python3.12 -m thermal_efficiency envelope examples/process.json
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
PYTHONPATH=src python3.12 scripts/study.py main --replay
PYTHONPATH=src python3.12 scripts/calibrate.py --replay
PYTHONPATH=src python3.12 scripts/report.py --replay
PYTHONPATH=src python3.12 scripts/verify.py
```

`fit-surrogate INPUT.json` accepts `calibration_data` rows and a `protocol`
object; their field definitions and a retained fit are in
`experiments/surrogate-protocol.json` and `results/calibration.json`. For an SDK
example, call `fit_surrogate(result['surrogate']['calibration_data'], protocol)`;
never pass the holdout rows. A rejected assessment must not be promoted to control.

`simulate` accepts ThermalPlant/ThermalScenario dataclasses or JSON records.
Controllers are `rule`, `predictive`, or an object with `kind` and, for the rule,
`threshold_eur_kwh`/`charge_kw`. Main's exact tuned configuration is in the frozen
protocol. Trace results contain useful heating/cooling, complete electricity,
states, residuals, fallback and service failures. JSON errors exit 2.

`export_flexibility({'plant': plant_record, 'scenario': scenario_record}, N)`
requires the full N-interval horizon; `validate_trajectory(envelope, actions)`
checks all dynamics and service. The exported process example contains explicit
heat backup where needed. Model/unit/version/hash changes require revalidation.

FND-01 validation uses the owning `research-contracts` release and a Python that
**already has** its pinned JSON Schema dependencies. Set `VALIDATOR_PYTHON` to
that existing interpreter and `DEPENDENCY_SITE` to its read-only site-packages;
do not install or modify an environment when Storage Guard fails.

```sh
PYTHONPATH=src "$VALIDATOR_PYTHON" scripts/check_contracts.py --contracts-repo ../research-contracts
PYTHONPATH=src "$VALIDATOR_PYTHON" scripts/check_source_export.py --contracts-repo ../research-contracts --dependency-site "$DEPENDENCY_SITE"
```

The source export also replays the original pilot and superseded main-v1 source
capsules. Capsules are bounded code/fixture snapshots, not repository histories.
`results/main-v1/contracts/` retains historical pre-publication exports and their
known old namespace/counting issues; **only `results/contracts/` is the current
validated exchange**. First outcomes are never overwritten by replay.
