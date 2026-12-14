# Shared radiant audit reader correction

The original audit compares an ordered JSON list directly with the
source decoder's tuple. Version 1.0.1 converts the list to a tuple in
memory before calling the original audit. It preserves each name and
position. The source tapes, choices, thresholds, result bytes and
certificate checks are inherited.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B audit_normalized.py replay --audit-freeze-sha256 <pin-from-verification>
```

[Protocol](protocol.json) · [Preserved audit failure](../results/first-audit-attempt.json)
