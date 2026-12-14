# Choosing the hour of a radiant reading

A shared trigger chooses one radiant request in each two-hour block.
It requests during **49.99–50.01%** of scored issues. In the one-hour
room-air forecasts, its worst penalties against hourly radiant
readings are **15.157 mK MAE** and **38.338 mK absolute p95**.
Both exceed the registered limits of 10 and 20 mK. The trigger
meets both limits in one of eight room, year and parity comparisons.

The worst penalties for a fixed two-hour phase are 15.720 and
48.963 mK. Against the driver-only comparison, the trigger lowers
MAE in all eight cases. The largest penalty within each row can come
from a different room or phase.

| Comparison | Year 1 worst MAE / p95 increase (mK) | Year 2 worst MAE / p95 increase (mK) |
| --- | ---: | ---: |
| Driver only | 24.034 / 42.596 | 31.406 / 93.367 |
| Fixed two-hour phase | 12.475 / 30.705 | 15.720 / 48.963 |
| Trigger | 11.766 / 35.955 | 15.157 / 38.338 |
| Separate hindsight minima | −2.171 / −15.325 | 4.942 / 12.371 |

In Year 1, the worst p95 penalty rises with the trigger from
30.705 to 35.955 mK. It falls from 48.963 to 38.338 mK in Year 2.
Room-specific outcomes and both UTC phases are retained.

## What the same read budget can support

The retrospective calculation chooses the request from each pair
using the realized forecast errors. For MAE it sums the smaller
absolute error total in each block. For p95 it finds the smallest
error cutoff at which the best per-block counts cover at least 95%
of scored issues. Both marginal minima stay within the registered
limits in every room, phase and year. Each minimum can use a
different schedule. A shared causal schedule that attains both
targets remains unestablished.

## Selection, matched observations and limits

The trigger compares two air predictions at the first slot. One
uses the frozen driver-based radiant estimate. The other carries
the latest sampled radiant-air gap onto the current room-air
reading. The December training subset selects a 160 mK prediction
disagreement threshold from six candidates using 748 issues.
No candidate meets the two margins throughout the training
comparisons. The selection card is persisted before evaluating the
3,437 Year 1 and 3,232 Year 2 issues. The five early February UTC
issues at the Year 2 archive boundary retain their original labels.
Hourly and both fixed-phase controls exactly reproduce the preceding
cadence study. [Selection card](../../../../successors/nist-room-radiant-trigger-v1/results/calibration.json) ·
[Protocol](../../../../successors/nist-room-radiant-trigger-v1/protocol.json) ·
[Preceding cadence study](nist-room-radiant-cadence-findings.md)

The forecast models use the same held weather and HVAC inputs for
the lead. Study years describe two periods in one NIST test house.
Archive withholding counts requests under a modeled schedule.
Live device polling cost, sensor outages, transfer to other houses
and closed-loop effects remain open. [NIST archive](https://pages.nist.gov/netzero/data.html) ·
[Exact results](../../../../successors/nist-room-radiant-trigger-v1/results/study.json) ·
[Verification](nist-room-radiant-trigger-verification.json)
