# Reusing the last measured radiant residual between reads

Version 1.0.1 fixes a one-pass metric iterator that stopped the
first capture before selection. It preserves the original predictor,
calibration, measurement schedule and test criteria.
[First failure](../nist-room-radiant-innovation-v1/results/first-attempt-failure.json) ·
[Deviation](deviation.json)

Keep the earlier requests and their one-read-per-two-hour budget.
At a scheduled request, compare each available radiant reading
with the driver-only estimate for that room and issue. Cache their
difference. At a skipped issue, add a decayed version of that
residual to the current driver estimate before applying the frozen
one-hour air-temperature model. Requested issues retain the
inherited hourly-measurement rule.
[NIST archive](https://pages.nist.gov/netzero/data.html) ·
[Trigger comparison](../nist-room-radiant-trigger-v1/README.md)

The newest usable sample in each room expires after four hours.
When it is unavailable, the forecast falls back to the driver estimate.
For each positive retention value, age is elapsed issue hours. The
applied correction equals retention raised to that age times the
sampled residual, with one of four magnitude caps. Screen the
adjusted radiant estimate at the same limits as the parent.
Compare the unchanged driver forecast and the last measured
radiant-air gap translated to current air.

One card shared by both rooms and UTC parities is selected on the
inherited training window before the test results are written.
The loss is the largest increase in MAE or p95 relative to its limit
against hourly radiant. The test limits remain 10 and 20 mK.
Every registered card is also scored as a descriptive sensitivity.
Transfer the selected card to the matched fixed-first schedule
for both parities. No arm adds requests, changes the rated sample
age or fits new thermal-model coefficients.

The method tests a causal model on archived issue labels and one
test house. Recorded data release timing, live faults, operational
energy and closed-loop comfort remain unverified.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_reuse.py replay --freeze-sha256 <pin>
python3.12 -B verify_reuse.py <pin>
```

[Findings](../../docs/results/2026/11-27/nist-room-radiant-innovation-findings.md) ·
[Verification](../../docs/results/2026/11-27/nist-room-radiant-innovation-verification.json)
