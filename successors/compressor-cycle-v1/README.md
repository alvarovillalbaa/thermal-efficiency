# EN-04 compressor cycles

Compare fixed-output periodic on/off heating with the same source modulator.
Read the [inputs](inputs.json), [protocol](protocol.json), [derivation](reference.md)
and [findings](../../docs/results/2026/11-19/compressor-cycle-findings.md).
All dwell and startup additions are authored sensitivities. The study preserves
earlier models,failed surrogate outcomes and source protocols.

After local freezing,from this directory:

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

Use the actual SHA256pins in the [verification receipt](../../docs/results/2026/11-19/compressor-cycle-verification.json).
Exact arithmetic and constant-forcing cycle certificates are not equipment
validation,annual-efficiency proof or physical operating commands.
