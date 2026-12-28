# Does HVAC telemetry improve one-hour room forecasts?

This study reuses the public NIST Year 1 hourly measurements.
All fitted arms use the origin's outdoor–indoor temperature difference.
The additional inputs are the electrical demand of the heat pump, the
supply-minus-return air temperature difference, or both. The later
power report only classifies errors by the two hourly power labels.
[Fixed protocol](protocol.json) ·
[Earlier low-power study](../nist-room-drift-v1.0.1/README.md) ·
[Public NIST data](https://pages.nist.gov/netzero/data.html)

The paired errors apply to the same later records on each room,
including transitions across the inherited 200 W threshold. These
records contain hourly averages and represent one test dwelling.

Replay from this directory with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
