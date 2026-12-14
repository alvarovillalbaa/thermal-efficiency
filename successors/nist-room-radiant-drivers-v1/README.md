# Reconstructing a delayed radiant measurement from timely drivers

The [previous delay study](../nist-room-radiant-delay-v1/README.md)
estimated the current radiant-air gap from the earlier gap alone. Its
benefit over a fixed training mean did not persist across both years.
This version estimates the gap from the issue outdoor-air gradient,
heat-pump electrical power, supply-return temperature difference, most
recent hourly air change and the already-available filtered-air state.
Adding the delayed radiant-air gap to the same drivers isolates its
incremental forecast value. The driver-only arm uses no radiant input.

All models estimate the current gap on the original Year 1 calibration
roster. Both test years use the prior matched evaluation clocks. The
room forecasts retain the same rounded passive coefficients and hold
weather, HVAC and the radiant proxy over each forecast. The independent
audit checks the exact least-squares optimality conditions and scores the
same test dates from the inherited source CSVs and hourly air tape.

The test withholds timely radiant data on complete archive windows.
Actual missingness, measured release delays, other buildings and effects
on energy or comfort remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_drivers.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_drivers.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-radiant-drivers-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-radiant-drivers-verification.json)
