# Room forecast errors under delayed measurements

For the one-hour horizon with one extra hour of delay, training on
the actual age of all inputs improves mean absolute error (MAE) over
stale persistence. The frozen nominal fit gives lower pooled MAE than
the refit in both rooms. Supplying on-time outdoor and equipment
aggregates with the same stale room readings lowers the refit's MAE
from **0.1674 to 0.1587 K** in the living room and from
**0.1638 to 0.1518 K** in the bedroom. All arms use the same 4,286
issue and endpoint pairs per room.
[Frozen protocol](../../../../successors/nist-room-latency-v1/protocol.json) ·
[Recorded result](../../../../successors/nist-room-latency-v1/results/study.json)

| One-hour forecast, MAE (K) | Living room | Bedroom |
|---|---:|---:|
| Frozen nominal fit, on-time inputs | 0.1068 | 0.1112 |
| Last available room value, one extra hour | 0.1699 | 0.1656 |
| Frozen nominal fit, one extra hour | 0.1651 | 0.1634 |
| Refit to input age, one extra hour | 0.1674 | 0.1638 |
| Same stale room, weather and equipment on time | 0.1587 | 0.1518 |

For the primary comparison, timely drivers lower daily MAE relative
to the all-delayed refit on **102 of 182** UTC days in the living
room and **137 of 182** in the bedroom. The 95th percentile falls
from 0.5328 to 0.4658 K and from 0.5371 to 0.5009 K respectively.
With two extra hours of room delay, timely drivers give one-hour
errors of 0.2075 and 0.1840 K, against 0.2159 and 0.1996 K for
stale persistence.

At twelve hours and one extra hour of delay, timely drivers raise
living-room MAE from 0.3795 to 0.3839 K, with stale persistence at
0.3755 K. In the bedroom they lower the refit's MAE from 0.3284
to 0.3248 K. Bedroom persistence at this horizon has a lower 95th
percentile absolute error, 0.7583 K versus 0.8001 K. The full
results report errors and daily contrasts at 1, 3, 6 and 12 hours.

Under the selected timestamp convention, an hour-labelled aggregate
first becomes available at the end of its interval. Extra delay is
measured from that end. The earlier minute/hour check supports this
interpretation for selected HVAC cells. This study uses the same
assumption for the indoor and outdoor aggregates. Actual arrival time,
the whole-year aggregation rule and transfer to another dwelling
remain open. A public SML2010 archive from another dwelling was
identified. The command-line transfer failed before HTTP, the
approval policy denied elevated shell network access, and the
browser access host was unavailable.
[NIST data](https://pages.nist.gov/netzero/data.html) ·
[Minute/hour reconciliation](../11-21/nist-minute-parity-findings.md) ·
[UCI SML2010](https://doi.org/10.24432/C5RS3S) ·
[Verification](nist-room-latency-verification.json)
