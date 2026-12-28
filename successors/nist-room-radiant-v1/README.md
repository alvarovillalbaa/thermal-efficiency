# Measured radiant-sensor temperatures in NIST room forecasts

The [passive memory study](../nist-room-thermal-memory-v1/README.md)
used filtered room air as a proxy for a slow temperature state.
This successor compares that proxy with the archive's two radiant
sensor channels at the same recording label as the origin air.
The data dictionary describes a dry-bulb reading within each
radiant sensor, averaged over the hour. The reading does not
identify a wall temperature or a physical heat transfer.
[NIST NZERTF data and metadata](https://pages.nist.gov/netzero/data.html)

Both rooms require a valid sensor value in the authored 10–40 °C
screen, and all arms use the resulting common cohort. The inherited
time convention releases an hourly observation one hour after its
label. The previous warm-up, the original UTC train cut, and the
7/8 air-proxy retention are preserved. No radiant observation
after issue enters a rollout or its admission.

Refit the same passive one-hour models on the common Year 1
training origins. The optional second gradient is either filtered
air minus current air or measured radiant sensor minus current air.
Both temperature-gradient weights are nonnegative and sum to at
most one. The intercept and HVAC power and duct terms retain their
previous definitions. Keep exact least-squares certificates.

At one and six hours compare persistence, base, dynamic air proxy,
held air proxy and held radiant sensor. Every recursive arm uses
the same observed origin state and holds weather and HVAC inputs.
The dynamic air proxy updates from already predicted air. Holding
both additional states makes their rollout rules identical. The
independent check reads the radiant columns separately and reruns
the existing integer forecast and exact fit audit over the new
admission tape.

This is an archive comparison of one instrumented house. Overlapping
windows are retained as paired descriptive evidence. The result
does not estimate radiant heat exchange, closed-loop control
performance or energy savings.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_radiant.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_radiant.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-radiant-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-radiant-verification.json)
