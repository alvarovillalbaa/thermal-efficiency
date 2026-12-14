# The one-hour HVAC improvement erodes at longer horizons

At twelve hours, iterating the one-hour HVAC model with the origin's
weather and HVAC inputs held fixed gives **0.682 K** mean absolute
error in the living room and **0.454 K** in the bedroom. Training
directly on the twelve-hour endpoint lowers those errors to **0.377 K**
and **0.319 K**. Persistence scores **0.373 K** and **0.320 K**.
The direct HVAC model has higher MAE than the direct gradient model
in both rooms at six and twelve hours.
[Public NIST measurements](https://pages.nist.gov/netzero/data.html) ·
[Frozen protocol](../../../../successors/nist-room-horizon-v1/protocol.json)

| Room | Horizon (h) | Matched test windows | Persistence (K) | Recursive HVAC, origin inputs (K) | Direct gradient (K) | Direct HVAC (K) | Recursive HVAC, measured future drivers (K) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Living room | 1 | 4,302 | 0.111 | 0.107 | 0.111 | 0.107 | 0.107 |
| Living room | 3 | 4,286 | 0.216 | 0.236 | 0.216 | 0.212 | 0.205 |
| Living room | 6 | 4,262 | 0.312 | 0.406 | 0.312 | 0.313 | 0.300 |
| Living room | 12 | 4,218 | 0.373 | 0.682 | 0.373 | 0.377 | 0.416 |
| Bedroom | 1 | 4,302 | 0.115 | 0.112 | 0.115 | 0.112 | 0.112 |
| Bedroom | 3 | 4,286 | 0.200 | 0.212 | 0.200 | 0.200 | 0.190 |
| Bedroom | 6 | 4,262 | 0.273 | 0.322 | 0.270 | 0.272 | 0.259 |
| Bedroom | 12 | 4,218 | 0.320 | 0.454 | 0.316 | 0.319 | 0.314 |

At six hours, giving the recursive HVAC model the actual later
outdoor temperature, electrical power and duct temperature difference
reduces error versus persistence in both rooms. At twelve hours,
the living-room error still rises to 0.416 K versus 0.373 K.
Among the 678 twelve-hour windows with low power throughout,
the measured-driver diagnostic reduces the error from 0.575 to
0.471 K in the living room and from 0.364 to 0.242 K in the bedroom.
Across the 1,627 windows with high power throughout, it raises the
error in both rooms. All power categories use the same 200 W split
as the one-hour study.
[All seven arms and power categories](../../../../successors/nist-room-horizon-v1/results/study.json)

## Timing and measurement

All arms begin at the first measured temperature and score just the
endpoint. Each horizon requires an unbroken series of eligible hour
edges entirely within the chronological training or test period.
The number of admissible windows changes with the horizon. The
windows overlap within the same test dwelling. Both one-hour direct
fits and the corresponding primary error metrics reproduce the
earlier experiment exactly.

The recursive twelve-hour forecasts respond much more strongly to
the origin duct reading than the direct fits. The predicted endpoint
changes by 0.0841 K per kelvin of duct temperature difference in the
recursive living-room model, versus 0.0052 K in the direct fit. In the
bedroom the two sensitivities are 0.0473 and 0.0070 K per kelvin.
These are predictive coefficients under the specified input
conditions. At twelve hours the direct model's maximum absolute
error is 3.378 K in the living room and 2.579 K in the bedroom.
Persistence has maxima of 3.100 and 2.254 K.

The measured-driver comparison is retrospective and inherits the
actual building control sequence. It supplies future weather and HVAC
readings while propagating the estimated room temperature. The
recorded duct temperatures describe a proxy for heat delivery.
Longer-horizon performance elsewhere, future control response, and
equipment efficiency remain open.
[Earlier one-hour study](../../../../successors/nist-hvac-forecast-v1/README.md)

The independent calculation reconstructs 238,952 endpoint forecasts
using a closed-form expansion of the thermal recursion. It checks
16 direct-fit optima and all window admissions. Python 3.11 and 3.12
reproduce the archived study and audit bytes.
[Independent audit](../../../../successors/nist-room-horizon-v1/results/audit.json) ·
[Verification](nist-room-horizon-verification.json)
