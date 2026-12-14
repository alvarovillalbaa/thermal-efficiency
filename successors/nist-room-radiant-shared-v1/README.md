# Shared radiant requests under four error limits

The [trigger study](../nist-room-radiant-trigger-v1/README.md)
minimizes hindsight error separately for each room and metric. Here
each calendar block uses a single decision for both rooms. We test
simultaneous limits on mean and 95th-percentile absolute errors.

Each action contributes a sum of absolute errors and a count above
the allowed p95 cutoff in each room. A complete calendar that meets
all four additive budgets certifies feasibility. A weighted sum whose
exact minimum already exceeds its weighted budget certifies
impossibility. The report keeps cases without either certificate.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_shared.py replay --freeze-sha256 <pin-from-verification>
python3.12 -B audit_shared.py --freeze-sha256 <pin-from-verification>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/nist-room-radiant-shared-findings.md) · [Verification](../../docs/results/2026/11-26/nist-room-radiant-shared-verification.json)
