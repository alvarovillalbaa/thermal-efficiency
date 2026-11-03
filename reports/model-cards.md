# Model cards

Last updated: 2026-11-04

| Model | Validity and lineage | Verification / acceptance |
|---|---|---|
| Bilinear heat-pump maps | Invented-heating-v1 and invented-cooling-v1; closed source −10..65°C, supply 7..60°C axes; flow ≤2 kg/s, assumed constant rating | No extrapolation; no measured fit, uncertainty calibration or manufacturer evidence |
| One-zone building | Exact constant-forcing RC; assumed C/H and explicit initial temperature; dry zone, heating/cooling only | Analytical and interval-subdivision checks pass; not transferable to real sites without validation |
| Process loop | 60/45°C hot water, 7/12°C cooling; assumed constant specific heat, ideal service heat exchanger | Rate, flow and energy accounting; product quality, transport lag and interruptions beyond delivered shortfall unvalidated |
| Thermal store | Assumed 6 kWh, 6 kW, eta charge/discharge .95, linear standing loss .01/h | Bounds, conversions, endpoint energy and cooling-potential sign checked; no vessel calibration |
| Two-node teacher | Invented air/mass C=2/8 kWh/K and external/coupling H=.15/.25 kW/K | Independent higher-order numerical reference; step-size verified, no physical calibration |
| Fitted one-node surrogate | Four January groups, 768 rows; separate two March groups, 384 rows; IDs and fitted parameters in `results/calibration.json` | 0.1°C one-step, .25°C rollout, .8 kW equivalent-heat thresholds frozen before fit; rollout fails, **rejected for control** |

The surrogate's source IDs, domains, training end, fitted coefficients and
acceptance assessment travel with the artifact. Main control uses the analytical
plant model, not the rejected fitted approximation. No model has an empirical
validation status. All source/rights conditions are in the input catalog.
