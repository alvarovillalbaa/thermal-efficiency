# thermal-efficiency

Last updated: 2026-11-04

EN-04: offline thermal-system comparison SDK for heating, cooling and a 60°C
process loop. Python 3.11+; execution needs only the standard library.

```sh
PYTHONPATH=src python3.12 -m thermal_efficiency demo
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
```

The SDK compares heat recovery and thermal storage with rule-based and predictive
control while retaining electrical auxiliaries, backup, stored energy, service
failures and signed environmental exchange. Its public interfaces are
`simulate(plant, scenario, controller)`, `fit_surrogate(calibration_data, protocol)`
and `export_flexibility(state, horizon)`.

Start with the [source spec](docs/sources/EN-04-thermal-efficiency.md) and
[physical boundary](docs/references/model.md). All bundled maps, buildings and
process loads are hypothetical. Synthetic calibration, forecast and robustness
results cannot establish real equipment efficiency, climate transfer, process
product quality or operating safety. No code redistribution license is assigned.
