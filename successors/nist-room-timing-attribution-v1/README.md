# Why fresher inputs transfer differently across NIST test years

This study crosses two frozen coefficient cards with the timing of
outdoor weather and HVAC measurements. Both timing choices use the
same stale room temperature and the same measured target. The eight
combinations include both original forecasts and six diagnostic
swaps. The HVAC group consists of electric power and the duct
supply-minus-return temperature difference. [Parent transfer study](../nist-room-transfer-v1/README.md) · [NIST measurements](https://pages.nist.gov/netzero/data.html)

For each factor, average its change in mean absolute error over all
orders of applying the three changes. The contributions sum exactly
to the difference between the two original forecasts. Signed
components describe the forecast comparison and can cancel.

The cross-year shift also has a separate decomposition. Use UTC issue
month and the transition across the inherited 200 W HVAC power
threshold between the two driver observations. For each cell with
enough issues in both years, write the change in its weighted loss
difference as a change in frequency and a change within the cell. The
first term weights the frequency change by the two-year mean loss
difference. The second weights the change in loss difference by the
two-year mean frequency. Keep the full weighted contribution of
low-support cells as a third term. The same calculation with power
regime alone reports the sensitivity to calendar stratification.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/nist-room-timing-attribution-findings.md) · [Verification](../../docs/results/2026/11-25/nist-room-timing-attribution-verification.json)
