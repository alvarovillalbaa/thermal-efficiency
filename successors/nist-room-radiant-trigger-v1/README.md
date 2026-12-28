# Choosing one radiant read every two hours

The [periodic cadence study](../nist-room-radiant-cadence-v1/README.md)
finds that reading at a fixed phase every two hours exceeds the
one-hour forecast margins. This study preserves the read budget and
tests a causal choice between the two slots. It requests early when
the frozen driver forecast and the last sampled radiant-air gap imply
different one-hour air forecasts.

The schedule uses air and drivers available by issue and records both
UTC block alignments. Its comparison with separate hindsight minima
for MAE and p95 bounds what a better choice could achieve with the same
per-block budget and forecast arms.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_trigger.py replay --freeze-sha256 <pin-from-verification>
python3.12 -B audit_trigger.py --freeze-sha256 <pin-from-verification>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-radiant-trigger-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-radiant-trigger-verification.json)
