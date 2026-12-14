# Conditional minute/hour source parity

Date: 2026-11-21. Owner: EN-04.

This bounded source study retains two64KiB minute prefixes and minute metadata,
then compares the first three hourly records per year under all registered
time-label,temperature-coordinate and numerical-encoding alternatives.
It preserves the old source intake and empirical HOLD. No source value is
repaired and no physical parameter or thermal model is fitted.

Read the [protocol](protocol.json), [derivation and limits](reference.md),
[requests](requests-direct.json), [source manifest](source/manifest.json),
[Git lineage](source/git-lineage.json), [source binding](source-binding.json),
[freeze](freeze.json), [study](results/study.json), [audit](results/audit.json),
and [findings](../../docs/results/2026/11-21/nist-minute-parity-findings.md).

```sh
python3 -B -m unittest discover -s successors/nist-minute-parity-v1/tests
python3 -B successors/nist-minute-parity-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/nist-minute-parity-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

The complete minute objects and their digests are not acquired. Prefix-level
numerical compatibility cannot establish physical units, clock semantics,
year-long validity, useful-heat output, COP or native consumer admission.
