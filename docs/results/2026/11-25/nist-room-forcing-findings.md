# Historical drivers reduce twelve-hour room forecast error

Reusing inputs from the same UTC hour over the previous seven days
lowers twelve-hour MAE from **0.682 to 0.395 K** in the living room
and from **0.454 to 0.331 K** in the bedroom. Holding the measured
room temperature flat still gives lower pooled error in both rooms.
The comparison uses the same 4,218 test windows per room at twelve
hours. [NIST Year 1 measurements](https://pages.nist.gov/netzero/data.html).

| Twelve-hour forecast | Living room MAE (K) | Bedroom MAE (K) |
| --- | ---: | ---: |
| Persistence | 0.373 | 0.320 |
| Frozen direct HVAC | 0.377 | 0.319 |
| Recursive HVAC, hold origin inputs | 0.682 | 0.454 |
| Recursive HVAC, same-clock history | 0.395 | 0.331 |
| Recursive HVAC, damped history | 0.471 | 0.331 |
| Retrospective, measured later outdoor temperatures | 0.671 | 0.506 |
| Retrospective, measured later HVAC inputs | 0.599 | 0.341 |
| Retrospective, all measured later inputs | 0.416 | 0.314 |

At three hours, the same-clock forecast scores 0.215 and 0.198 K,
against 0.216 and 0.200 K for persistence. At six hours persistence
has lower error in both rooms. The damped forecast selects retention
factors of 7/8 for outdoor temperature and 3/4 for both HVAC inputs
on the earlier calibration period. At twelve hours, damped forecasts
improve the average errors of all three individual drivers relative
to the undamped history. The undamped history yields lower endpoint
temperature MAE in both rooms.

In the twelve-hour bedroom diagnostic, changing only future outdoor
temperature raises MAE from 0.454 to 0.506 K. Changing only the future
equipment inputs lowers it to 0.341 K. Substituting both lowers it to
0.314 K. The affine model's signed weather and equipment effects add
exactly. The interaction in absolute error was −0.079 K in the bedroom
and −0.171 K in the living room. Those interactions describe the
scoring of coupled forecast errors on the recorded operating history.
[Exact metrics and power-regime breakdowns](../../../../successors/nist-room-forcing-v1/results/study.json).

The independent audit matched all 17,176 hourly room edges, checked
all 36 training-grid losses, and reproduced the 153,192 recursive
endpoint forecasts using an affine expansion. The 51,064 persistence
and direct-HVAC endpoints were also reconstructed independently.
The exact integer execution reproduces the first rational result
byte for byte. Every historical input
used for test had its last admission reading available at least
twelve hours before the corresponding forecast. The hourly origin
record is assumed available at issue time. The results cover one
test dwelling with simulated occupancy. Transfer to a different
dwelling and response under a different controller remain open.
[Method](../../../../successors/nist-room-forcing-v1/README.md) ·
[Integer replay](../../../../successors/nist-room-forcing-v1.0.1/README.md) ·
[Verification](nist-room-forcing-verification.json).
