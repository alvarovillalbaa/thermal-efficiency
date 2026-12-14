# Choosing the radiant read from conditions at the start of the block

The prior [shared hindsight comparison](../nist-room-radiant-shared-v1/README.md)
finds a feasible one-read schedule in all four test calendars.
Here a small decision tree chooses the first or second slot using
only the first slot's issue clock, air history and issued HVAC and
weather drivers. A missing issue or prior air reading defers the
request to the second slot. The same tree serves both rooms and UTC
alignments. Requested and skipped issues keep the predecessor's
frozen forecast arms, including invalid-radiant fallback.

Fit from complete December blocks strictly before the validation
boundary. Each fitted leaf chooses the request action with the lower
sum of absolute error and, for positive tail weights, a charge for
each room error above its fit-period hourly p95 plus 20 mK. Choose
depth and weight on the later December block sequence using the
original MAE and p95 margins. Freeze the choice before the February
through June comparisons. Report both test years and alignments
against the original trigger, fixed phases and hourly measurements.

The upstream air and driver forecast models were trained on a period
that includes these December dates. The chronological split governs
scheduler selection. Test outcomes are a retrospective challenge on
the retained archive from one [NIST test house](https://pages.nist.gov/netzero/data.html).
The archived issue label is the assumed observation release time.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_risk.py replay --freeze-sha256 <pin>
python3.12 -B audit_risk.py --freeze-sha256 <pin>
```
