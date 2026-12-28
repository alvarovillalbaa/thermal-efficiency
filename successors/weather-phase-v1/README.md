# EN04 unknown daily weather phase

The [protocol](protocol.json),[inputs](inputs.json) and [derivation](reference.md)
extend the inherited compressor family with an authored24h outdoor sinusoid.
Unknown phase is quantified universally,with continuous comfort bounds rather
than sampled trajectories. All source outcomes remain unchanged. No measurements,
electrical saving,finite-horizon initialization or new downstream offer follows.

After local freezing,using an existing Python3.11+runtime:

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

First captures refuse overwrite. The [findings](../../docs/results/2026/11-19/weather-phase-findings.md)
and [verification receipt](../../docs/results/2026/11-19/weather-phase-verification.json)
record the final boundary and preservation evidence. Raw rational intervals in
the study remain authoritative over displayed rounding.
