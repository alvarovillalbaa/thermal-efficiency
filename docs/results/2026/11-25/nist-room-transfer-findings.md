# The Year 1 timing advantage weakens in Year 2

The frozen models failed the registered transfer criterion. With the target
room reading one extra hour late and a one-hour forecast, on-time weather and
HVAC inputs lowered pooled MAE in both rooms during February through June of
Year 1. In the same months of Year 2, that model raised living-room MAE by
0.01050 K and lowered bedroom MAE by 0.00067 K. Each pair uses the same issues
and targets within its room and year.

| Year | Room | Issues | Stale persistence MAE (K) | Nominal fit MAE (K) | Delayed drivers MAE (K) | On-time drivers MAE (K) |
|---|---|---:|---:|---:|---:|---:|
| 1 | Living room | 3,555 | 0.16276 | 0.15628 | 0.15785 | 0.15252 |
| 1 | Master bedroom | 3,555 | 0.15868 | 0.15547 | 0.15574 | 0.14721 |
| 2 | Living room | 3,358 | 0.13586 | 0.13293 | 0.13562 | 0.14612 |
| 2 | Master bedroom | 3,358 | 0.14048 | 0.13737 | 0.13924 | 0.13857 |

The on-time model had lower daily MAE than the delayed-driver model on 41 of
143 observed Year 2 days in the living room and 79 in the bedroom. Its
living-room MAE was higher in all five Year 2 comparison months. On all
eligible Year 2 months, its one-hour MAE was also higher in both rooms, by
0.01185 K in the living room and 0.00029 K in the bedroom. The Year 2
one-hour penalty in the living room persisted at two extra hours of room delay
for the five common months. The Year 2 twelve-hour bedroom forecast improved
from 0.36379 to 0.35874 K on the common months at one extra hour of room delay.

## Evidence

The fixed screens retained 8,395 one-hour windows and 8,284 twelve-hour
windows per room in Year 2. At one hour, 362 labels failed complete-path
admission and three reached a time boundary. At twelve hours those counts
were 462 and 14. The report retains every registered delay, both horizons,
full-partition and monthly scores, and daily paired win counts. Each
prior Year 1 issue roster and the full-partition metrics for all 48
room, horizon, delay and model groups matched the archived results exactly.
[Protocol](../../../../successors/nist-room-transfer-v1/protocol.json) ·
[Exact result](../../../../successors/nist-room-transfer-v1/results/study.json) ·
[Verification](nist-room-transfer-verification.json)

The hosted bodies agree with their HTTPS response lengths and object ETags.
Their actual SHA-256 and MD5 values differ from the NIST index and the custom
HTTP metadata. The acquisition record keeps both sets of identities. The Year
2 HVAC and channel metadata downloads also match the existing local copies
byte for byte.
[Acquisition record](../../../../successors/nist-room-transfer-v1/acquisition.json) ·
[NIST NZERTF data catalogue](https://pages.nist.gov/netzero/data.html)

The test covers the same house after changes between the two NIST periods.
Calendar months provide approximate seasonal alignment. The forecasts use
assumed delays after aggregate completion and are conditional on archived
controller operation and complete-path admission. The comparison leaves the
cause of the performance shift, field transport latency and performance
in a different dwelling unresolved.
