# Working in thermal-efficiency

Last updated: 2026-11-04

Implement EN-04 only. Read README.md, docs/provenance/EN-04-thermal-efficiency.md
and docs/references/model.md before changing behavior. All shipped equipment
maps and scenarios are invented T2 fixtures. Simulation verification is not
equipment validation, commissioning or authority to operate a physical plant.

Preserve frozen protocols, code hashes and first outcomes. Outcome-dependent
changes require a new protocol and an explicit deviation. FND-01 owns portable
evidence contracts. Keep execution offline and standard-library only.

Run `PYTHONPATH=src python3.12 -m unittest discover -s tests/unit`,
`PYTHONPATH=src python3.12 scripts/verify.py` and `git diff --check`.
Respect Storage Guard. Do not install dependencies or environments when it fails.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
