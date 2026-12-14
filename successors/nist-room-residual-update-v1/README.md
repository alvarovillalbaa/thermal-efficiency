# Updating room forecasts after delayed outcome feedback

Reuse the sealed [NIST room transfer](../nist-room-transfer-v1/README.md)
for the living room and bedroom at one and twelve hours. The
coefficient cards and input availability stay fixed. The correction
only subtracts a bias estimated from earlier base forecast residuals.
A residual enters history when its target temperature is released,
one or four hours after the target hour ends. [NIST archive](https://pages.nist.gov/netzero/data.html)

On Year 1, compare the latest released residual within 24 hours, the
24- and 168-hour medians, and a 168-hour median from the same HVAC
power regime. Both regime tags use the power reading available to
the forecast that issued the residual. Compare half and full gains
and uncorrected forecasts. A 0.25 K cap applies before the gain.
Select one fixed method by matched-month MAE for each room, lead
and base forecast. Carry only those selections into Year 2.

Each feedback buffer uses exact UTC release times. It starts empty
at the beginning of its test period. Since the label arrives after
the target, a twelve-hour forecast cannot immediately use an error
from the prior issue. A separate audit reconstructs the allowed
history by timestamp slicing, independently scores all Year 1
candidates and repeats the Year 2 stress comparison. The model
retains the prior archive identity deviation and the original
input-channel and window exclusions.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/nist-room-residual-update-findings.md) · [Verification](../../docs/results/2026/11-25/nist-room-residual-update-verification.json)
