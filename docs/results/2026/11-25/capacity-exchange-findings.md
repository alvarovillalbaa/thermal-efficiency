# Comfort with sensible heat carried by capacity changes

The EN-04 successor keeps the thermal histories, initial bands, heating
tapes, weather and comfort limits of the joint disturbance study. This
version adds energy carried in and out when the effective heat capacity
changes. Added material enters within δ kelvin of the zone temperature
immediately before the exchange. Removed material leaves at the zone
temperature. The heat-error budget is independently ±1 W. [Model and proof](../../../../successors/capacity-exchange-v1/README.md)

Among the 171 boxes with variable capacity, the common maximum inlet
mismatch is enclosed by **0.00013538–0.47029302 K**, with endpoints
rounded outwards. The certificate is limited by the first-cycle
upper-temperature reserve of role 2021. The common obstruction comes from
the periodic limit of role 4163. The 64 boxes that allow both parameters
to vary have a separate common bracket of **0.55227818–4.10279499 K**.

| Inlet mismatch bound | Certified | Refuted | Unresolved |
| --- | ---: | ---: | ---: |
| 0.001 K | 170 | 0 | 1 |
| 0.010 K | 170 | 0 | 1 |
| 0.100 K | 162 | 0 | 9 |
| 0.500 K | 145 | 6 | 20 |
| 1.000 K | 137 | 19 | 15 |

The table covers the 171 variable-capacity boxes. All 64 jointly varying
boxes pass at 0.5 K, and 63 pass at 1 K with one unresolved. The 130
comfortable fixed-capacity boxes have no capacity exchange under this
contract and retain comfort at each tested budget. All 5,531 inherited
failures still have their zero-disturbance witnesses.

## Interpretation

For a box with minimum capacity c and maximum capacity M, the exact
uniform gain from inlet mismatch to zone temperature is (M−c)/c. The
proof bounds cumulative exchange even when the inlet mismatch changes sign
or capacity increases by jumps. Rapid cycles of bounded exponential
decrease followed by instant addition approach the gain.

For comfort, the sufficient bound divides the directed first-cycle and
periodic reserves of the two minimum-capacity plants by this gain. The
necessary bound uses a periodic limit at maximum capacity and a legal
conductance. Above the upper endpoint, sufficiently rapid, finite cycles
can violate comfort in the model. The gap between these bounds leaves room
for a sharper bound that couples the exchange gain to the underlying
temperature reserve along the same history.

The physical interpretation assumes sensible heat, instantaneous mixing
and flow determined by the net capacity change. Simultaneous inward and
outward flow at constant capacity would need its own throughput bound.
This synthetic study adds no field measurements. Calibration of capacity
and inlet histories, equipment qualification and fresh installation remain
open.

## Evidence and lineage

The exploratory successor was frozen after the prior cohort and 1 W
refinement were available. A second arithmetic implementation checks all
34,175 continuous cover cells, 470 periodic-limit jobs and four controls
for the sharp gain. All 342 directional temperature reserves meet the
0.0005 K enclosure target. The first development check looked for the
main study's freeze field in the targeted refinement. The retry checked
both actual fields and passed before the freeze. The failed receipt is
retained alongside the retry. [Development failure](capacity-exchange-development.json) · [Development retry](capacity-exchange-development-retry.json)

- [Protocol](../../../../successors/capacity-exchange-v1/protocol.json) and [freeze](../../../../successors/capacity-exchange-v1/freeze.json)
- [Study](../../../../successors/capacity-exchange-v1/results/study.json) and [arithmetic audit](../../../../successors/capacity-exchange-v1/results/audit.json)
- [Owner verification](capacity-exchange-verification.json)
