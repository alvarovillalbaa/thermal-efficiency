# thermal-efficiency

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Energy
<!-- project-family:end -->

Last updated: 2026-11-04

EN-04: offline thermal-system comparison SDK for heating, cooling and a 60°C
process loop. Python 3.11+; execution needs only the standard library.

Current delivery and proof limits are recorded in
[release status](docs/release-status.json).
Development delivery is integrated in
[PR #1](https://github.com/alvarovillalbaa/thermal-efficiency/pull/1).

```sh
PYTHONPATH=src python3.12 -m thermal_efficiency demo
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
```

The SDK compares heat recovery and thermal storage with rule-based and predictive
control while retaining electrical auxiliaries, backup, stored energy, service
failures and signed environmental exchange. Its public interfaces are
`simulate(plant, scenario, controller)`, `fit_surrogate(calibration_data, protocol)`
and `export_flexibility(state, horizon)`.

The [thesis](reports/thesis.md), [acceptance map](docs/references/acceptance.md),
[model cards](reports/model-cards.md) and [commands](docs/references/commands.md)
describe the 1296-run synthetic study and its limits. Run
`PYTHONPATH=src python3.12 scripts/study.py main --replay` to reproduce its complete
ledger. All first outcomes and protocol deviations are retained. The fitted
surrogate fails dynamic holdout tolerance and is explicitly rejected for control.

Start with the [source spec](docs/sources/EN-04-thermal-efficiency.md) and
[physical boundary](docs/references/model.md). All bundled maps, buildings and
process loads are hypothetical. Synthetic calibration, forecast and robustness
results cannot establish real equipment efficiency, climate transfer, process
product quality or operating safety. No code redistribution license is assigned.
