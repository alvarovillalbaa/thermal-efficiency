# Timely drivers help six-hour air forecasts with radiant readings withheld

At a six-hour forecast lead, the proxy using weather, HVAC and recent
air history lowers room-air mean absolute error (MAE) by **5.70–8.89 mK**
against persistence in both rooms and both test years. The 95th
percentile of absolute error also falls by **11.58–25.44 mK**. The proxy
receives no radiant readings. [NIST NZERTF data](https://pages.nist.gov/netzero/data.html)

At a one-hour forecast lead, adding timely drivers to the one-hour-old
radiant-air gap improves on both individual inputs in only **one of the
four** room-year tests. The primary criterion fails. Combining inputs
raises Year 2 living-room MAE by 25.45 mK against the delayed-gap baseline,
with higher daily error on all 137 matched days.
[Prior delay study](nist-room-radiant-delay-findings.md)

| Room and period | Timely radiant MAE | Training-mean gap MAE | Driver-only MAE | Aged gap MAE | Drivers plus aged gap MAE |
|:---|---:|---:|---:|---:|---:|
| Year 1 living room | 80.85 mK | 99.25 mK | 104.93 mK | 100.98 mK | 111.05 mK |
| Year 1 main bedroom | 90.48 mK | 108.14 mK | 107.49 mK | 108.79 mK | 106.93 mK |
| Year 2 living room | 61.04 mK | 73.71 mK | 92.57 mK | 72.31 mK | 97.76 mK |
| Year 2 main bedroom | 70.19 mK | 80.20 mK | 90.95 mK | 79.38 mK | 91.77 mK |

The driver-only model has larger radiant reconstruction MAE than the
training-mean gap in all four room-year comparisons. Its six-hour
room-air MAE is nevertheless lower than that comparator in every case.
These results show that a better six-hour air forecast can coincide with
a worse estimate of the hourly radiant reading. No proxy prediction
needed clipping to the inherited sensor screen.

Each proxy estimates the issue radiant-air gap using one Year 1 training
roster of 4,123 issues. The four delays and all comparators use the same
test windows at each horizon. One-hour tests contain 3,417 and 3,207
origins in Years 1 and 2, and six-hour tests contain 3,401 and 3,182.
The inherited passive forecast holds issue weather, HVAC and the radiant
estimate throughout the rollout. The two test periods come from one house.
The study uses withheld-channel replay and leaves real missingness, other
buildings, future HVAC variation, and closed-loop energy or comfort open.

[Protocol](../../../../successors/nist-room-radiant-drivers-v1/protocol.json) ·
[Exact scores](../../../../successors/nist-room-radiant-drivers-v1/results/study.json) ·
[Verification](nist-room-radiant-drivers-verification.json)
