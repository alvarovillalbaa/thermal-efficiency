# Reciprocal heat exchange in the NIST test house

Fit a coupled one-hour temperature model to the living room and main
bedroom. Both rooms use the same hourly weather and HVAC drivers. Add a
single exchange term that warms the cooler room and cools the warmer
room in proportion to their temperature difference. Scale the two
temperature responses so that the exchange cancels after weighting by
the assumed room heat capacities.

Compare against an otherwise identical model with zero exchange and a
signed, unconstrained diagnostic. Keep the Year 1 training partition
and evaluate the fixed fits in the two later periods. Three fixed
capacity ratios test sensitivity to an unknown physical parameter.
The fitted dimensionless coefficients describe hourly forecast
increments. Duct temperature difference and electrical power are
predictors, and actual room heat rates remain unmeasured here.
[NIST archive](https://pages.nist.gov/netzero/data.html)

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-25/nist-room-coupling-findings.md) ·
[Verification](../../docs/results/2026/11-25/nist-room-coupling-verification.json)
