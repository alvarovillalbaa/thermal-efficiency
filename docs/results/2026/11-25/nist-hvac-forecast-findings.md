# HVAC telemetry improves average room forecasts and has mixed effects across power changes

Adding both heat-pump electrical power and the supply-minus-return
air temperature difference lowers one-hour MAE by **0.00318 K**
in the living room and **0.00273 K** in the master bedroom relative
to the outdoor-gradient fit. In both rooms, the combined model
also improves on the gradient and electrical power model. Adding only
the duct difference to the gradient gives a lower error than adding
only electrical power in the living room, and a slightly higher error
in the bedroom.
[Public NIST dataset](https://pages.nist.gov/netzero/data.html) ·
[Frozen protocol](../../../../successors/nist-hvac-forecast-v1/protocol.json)

| Room | Persistence MAE (K) | Outdoor gradient (K) | Gradient and electric power (K) | Gradient and duct difference (K) | All three inputs (K) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Living room | 0.11063 | 0.11056 | 0.11049 | 0.10974 | 0.10738 |
| Master bedroom | 0.11523 | 0.11465 | 0.11328 | 0.11351 | 0.11192 |

The combined model improves 2,185 of 4,302 individual comparisons
in the living room and 2,356 in the bedroom. Its maximum absolute
error is 1.396 K in the living room and 1.718 K in the bedroom.
All fitted arms use the same training cohort with both power levels.
[All fit coefficients and monthly results](../../../../successors/nist-hvac-forecast-v1/results/study.json)

## Error by power regime

The inherited 200 W threshold classifies both hours by the sum of indoor
and outdoor heat-pump electrical power. Only the origin measurements
enter the forecast. The later power label defines the retrospective
subgroups below.

| Origin → ending power | Pairs per room | Living room gradient → combined MAE (K) | Bedroom gradient → combined MAE (K) |
| --- | ---: | ---: | ---: |
| Low → low | 1,500 | 0.12118 → 0.10775 | 0.11354 → 0.10576 |
| Low → high | 131 | 0.13007 → 0.11708 | 0.10029 → 0.09619 |
| High → low | 130 | 0.13230 → 0.11384 | 0.11853 → 0.13604 |
| High → high | 2,541 | 0.10217 → 0.10633 | 0.11585 → 0.11513 |

The living room and bedroom diverge when power moves from high
to low. During high-to-high hours, the combined model also has
higher error than simple persistence in both rooms.

## Source and evidence boundary

The three publisher-matched files contain the same 8,761 hourly
labels. Each room has 4,285 training pairs from July–December 2013
and 4,302 test pairs from January–June 2014. Each test cohort excludes
27 pairs for missing readings and 13 for the unchanged room or weather
screens. The one-hour average duct difference supplies a temperature
covariate. Sensible heat would also require matched mass airflow.
Longer rollouts, heat delivery, efficiency and response to curtailment
remain open.
[NIST measurement methods](https://doi.org/10.6028/jres.122.014)

The independent parser checks the complete join and all admissions.
It certifies eight exact least-squares optima and reconstructs all
43,020 held-out forecasts. Python 3.11 and 3.12 reproduce the study
and audit byte for byte.
[Independent audit](../../../../successors/nist-hvac-forecast-v1/results/audit.json) ·
[Verification](nist-hvac-forecast-verification.json)
