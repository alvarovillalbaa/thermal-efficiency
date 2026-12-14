# Daily room-temperature intervals across NIST test years

Reuse the frozen [room forecast transfer](../nist-room-transfer-v1/README.md)
at one extra hour of room-observation delay. Group forecasts by the UTC
timestamp at the end of the target average. A complete day has 24 target
hours per room and lead, with 96 forecasts in total per arm. Fit intervals
on February–June of Year 1, when the parent models were already frozen.
The main transfer comparison uses the same months of Year 2.
[NIST measurements](https://pages.nist.gov/netzero/data.html)

Use absolute forecast error within each room and lead. The marginal
half-width is the registered 90% order statistic, with a positive floor.
To handle simultaneous coverage, divide each error by its marginal
half-width, take the largest ratio in each calibration day, and fit the
same order statistic to those daily maxima. Compute this multiplier
for each lead individually and for both leads jointly. Apply the
resulting fixed half-widths without Year 2 adjustment.

For a diagnostic decision, compare the temperature interval to the
band 0.5 K above and below the stale room reading. Score declarations
of inside, declarations of outside and abstentions against the observed
temperature. Equality at the boundary counts as inside. This rule tests
the available forecast information for a specified temperature change.
It does not set an indoor comfort requirement.

The [protocol](protocol.json) records the dates, ranking and admission
rules. The [verification receipt](../../docs/results/2026/11-25/nist-room-day-bands-verification.json)
holds the frozen digest.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 SHA256
```
