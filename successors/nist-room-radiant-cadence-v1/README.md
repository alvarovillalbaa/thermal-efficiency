# Room forecasts with periodic radiant updates

The [driver study](../nist-room-radiant-drivers-v1/README.md) scores
fixed radiant ages on a common roster. Here the age varies with the
UTC issue clock. Each phase of each cadence is evaluated with the
same room-air and weather/HVAC support. A scheduled observation
uses the archive's established time label. No coefficients are refit.

Between scheduled updates, one policy uses the locked driver-only
proxy. The other carries the latest scheduled radiant-air gap
forward using current air. It falls back to the drivers when that
slot cannot provide a valid gap. Both use measured radiant at a
valid scheduled issue. The hourly control uses the same fallback
when a current reading is unavailable.

The loss from thinning is the matched change in air forecast error
against hourly updates. A cadence passes when every phase, room
and year stays within 10 mK MAE and 20 mK p95 of the hourly scores.
These are registered comparison margins. Coverage, scheduled
opportunities, cache uses and fallbacks are all recorded.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_cadence.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_cadence.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-radiant-cadence-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-radiant-cadence-verification.json)
