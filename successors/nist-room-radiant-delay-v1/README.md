# Room forecasting when the radiant reading arrives late

The [radiant-sensor comparison](../nist-room-radiant-v1/README.md)
used readings available at issue. This successor imposes an
additional release delay of one, two, four or six hours on the
radiant channel. Issue air, weather and HVAC remain available.
The same complete windows score every age and arm. The original
UTC training split separates calibration from both test years.
[NIST NZERTF data](https://pages.nist.gov/netzero/data.html)

For each aged radiant reading, take the air reading with the same
old label and form their difference. The unfitted correction adds
that difference to current air. The fitted correction uses the
same re-anchoring after predicting the current gap from the old
gap with an intercept and a slope in [0,1]. Only the training gaps
enter this fit. The training mean gap supplies a comparator that
uses neither current nor past radiant readings at issue.

Compare the two corrections with carrying forward the raw radiant
reading. The frozen one-hour room model sees the reconstructed
radiant value at issue. Six-hour propagation holds that value and
the issue weather and HVAC readings. Persistence, the frozen base
and timely radiant provide additional comparisons. The study
reports both radiant reconstruction error and subsequent room-air
forecast error. The independent reader checks the exact fit
conditions and all score blocks.

The ages are simulated on archived observations from one house.
The results cover available matched prior pairs. Actual telemetry
dropout and delivery jitter, live driver forecasts, transfer to
another building and closed-loop performance remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_delay.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_delay.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-radiant-delay-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-radiant-delay-verification.json)
