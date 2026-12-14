# A one-hour radiant delay removes most of the forecast advantage

At one hour of artificial radiant delay, estimating the current
radiant-minus-air difference from the earlier paired readings
reduces one-hour room-air MAE by **19.98–42.23 mK** compared with
carrying the old radiant reading forward. The correction beats
the training-mean gap in both rooms in Year 2. It worsens MAE
relative to that no-radiant-at-issue comparator in both rooms
in Year 1, so the registered criterion fails.
[NIST NZERTF data](https://pages.nist.gov/netzero/data.html)

| Period and room | Timely radiant (mK) | Raw one-hour-old radiant (mK) | Adapted one-hour-old gap (mK) | Training-mean gap (mK) |
|:---|---:|---:|---:|---:|
| Year 1 living room | 80.85 | 133.54 | 100.98 | 99.25 |
| Year 1 main bedroom | 90.48 | 128.77 | 108.79 | 108.14 |
| Year 2 living room | 61.04 | 114.55 | 72.31 | 73.71 |
| Year 2 main bedroom | 70.19 | 119.18 | 79.38 | 80.20 |

At one hour of sensor delay, the fitted slope on the old gap
is 0.217 in the living room and 0.197 in the bedroom. At the
longer tested delays the slope is below 0.039 in both rooms.
At a six-hour delay, the adapted one-hour MAE is within
0.03 mK of the training-mean gap in all four comparisons, after
rounding outwards. The gap model also lowers one-hour-delay
radiant reconstruction MAE against the training mean in all
four tests. That improvement transfers to the room-air forecast
in two tests. [Timely-sensor comparison](nist-room-radiant-findings.md)

At a six-hour forecast lead with one hour of radiant delay,
the adapted model beats the raw aged reading in three room-year
comparisons. In the Year 1 main bedroom, MAE rises from 255.71
to 258.18 mK. The model holds weather, HVAC and the supplied
radiant value throughout. The tests use the same windows at each
delay. They include 4,123 calibration origins, 3,417 and 3,207
one-hour test origins, and 3,401 and 3,182 six-hour test origins
in Years 1 and 2, respectively.

The models use archived readings known by the simulated issue.
The delays are imposed, and the study requires a matching old
air and radiant pair. Behavior under actual telemetry jitter or
dropouts and the effects on comfort or energy remain unverified.

[Protocol](../../../../successors/nist-room-radiant-delay-v1/protocol.json) ·
[Exact results](../../../../successors/nist-room-radiant-delay-v1/results/study.json) ·
[Verification](nist-room-radiant-delay-verification.json)
