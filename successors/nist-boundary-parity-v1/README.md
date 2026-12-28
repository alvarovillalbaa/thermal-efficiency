# Reported NIST cross-table proration and selected electrical boundaries

Version `en04/nist-boundary-parity/1.0.0`,2026-11-20.

The [protocol](protocol.json),[source review](source-review.json) and
[derivation](reference.md) compare143new normalized Table3tokens with the
168parent Table6tokens. All96matched comparisons,11annualchecks,12selected
electrical-boundary cards and6period contrasts remain. These are published-
table accounting diagnostics,without hourly acquisition or native calibration.

The [study](results/study.json),[audit](results/audit.json),
[findings](../../docs/results/2026/11-20/nist-boundary-parity-findings.md) and
[verification](../../docs/results/2026/11-20/nist-boundary-parity-verification.json)
retain every mismatch and source limit. New source captures are
[row-oriented](table3-rows.tsv) and [month-oriented](table3-months.csv),sharing
one PDF text channel and assessor. The original PDF/HTML/hourly bodies could
not be saved,and screenshot rasters did not reach the model. No visual or
independent human source review is claimed. The original
[reported-table study](../reported-heatpump-v1/README.md) remains immutable.

```sh
python3 -B -m unittest discover -s successors/nist-boundary-parity-v1/tests/unit
python3 -B successors/nist-boundary-parity-v1/intake.py
python3 -B successors/nist-boundary-parity-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/nist-boundary-parity-v1/audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Use exact pins from verification. The reported-day model and conditional
printing boxes do not identify physical missingness,measurement uncertainty,
causes of discrepancies,causal savings or complete HVAC/building efficiency.
Source/rights review,physical validation and source export/fresh installation
remain pending. No publication,hardware or operating authority follows.
