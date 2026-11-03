# Reference register

Last updated: 2026-11-04

The supplied ZIP is the intent source; exact copies and archive/member hashes
are retained beside this file. Current user authorization advances its proposed
EN-04 research/simulation work. Private ownership follows the existing personal
portfolio. No paid runs, installation, hardware or live control are required.

Opened on 2026-11-04:

- [EnergyPlus v26.2 plant-loop heat pumps](https://energyplus.readthedocs.io/en/v26.2.0/guides/engineering-reference/16.6-plant-loop-heat-pumps.html):
  equipment models condition output on inlet temperature/flow; source-side heat
  differs between heating and cooling. Used to check boundary conventions,
  not to import curves or claim EnergyPlus equivalence.
- [BOPTEST core KPIs](https://ibpsa.github.io/project1-boptest/docs-design/core_kpi.html):
  motivates separate energy, discomfort and peak measurements. This SDK reports
  absolute site units and hourly peaks; it does not claim BOPTEST's floor-area
  normalization or 15-minute peak convention.
- [BOPTEST API](https://ibpsa.github.io/project1-boptest/docs-userguide/api.html):
  version/test identity, metadata and initialization are reference integration
  requirements. No server, test case or BOPTEST data was executed/acquired.

None supplies measured performance evidence for the invented models. The maps'
entire domains, values, flow assumptions and missing instrumentation are in
`data/manifests/catalog.json`; extrapolation is rejected by the SDK.
