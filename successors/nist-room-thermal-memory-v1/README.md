# A passive slow state for room-temperature forecasting

Use the [paired NIST archive roster](../nist-room-coupling-v1/README.md)
to compare forecasts with a filtered room state, reciprocal room
exchange, both, or neither. The filtered state uses prior released
room temperatures. It resets at data gaps and at split boundaries,
and every fitted arm uses the same warm-up requirement.
[NIST source](https://pages.nist.gov/netzero/data.html)

For each room, the one-step model adds an intercept, two HVAC terms
and a nonnegative weighted sum of outdoor, other-room and filtered
state differences. Selected variants omit the exchange or memory
term. The reciprocal term uses the same coefficient and equal
assumed capacities. The constrained weights give a nonnegative
coefficient on the current room temperature after all modeled heat
exchange terms. With fixed external inputs the temperature and
filtered-state update is nonexpansive in the maximum norm before
fixed-point rounding. This bounds propagation of state perturbations.
It does not bound errors from omitted drivers.

Select one retention by a chronological split inside Year 1 training.
The two test periods remain outside selection and refitting. For the
six-hour comparison, initialize the memory from observed history,
then use the model's predicted temperatures to advance it. Hold
weather and HVAC inputs at the issue and test on identical windows.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B study.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-thermal-memory-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-thermal-memory-verification.json)
