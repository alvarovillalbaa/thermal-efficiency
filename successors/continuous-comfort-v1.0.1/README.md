# Continuous comfort v1.0.1: endpoint-gap metadata correction

This successor fixes only inward rounding from context-sensitive Decimal `abs`
in the source-endpoint gap diagnostic. The original v1 capture and passed
integral audit remain immutable; v1 exact readback subsequently refused malformed
gap intervals. See [deviation.json](deviation.json).

The [original integrator and reference](../continuous-comfort-v1/reference.md)
are reused byte-for-byte through pinned sources. Physics, exposed1296-row matrix,
864 building rows,432 process exclusions,precision and thresholds are unchanged.
This correction supplies no new independent dataset or physical evidence.

Use this directory's `study.py` with the original documented seal,capture,audit,
replay and audit-replay arguments and externally pinned hashes. Run its
`tests/unit` diagnostic controls plus all19 original T2 integrator controls.
First writes are exclusive; no source export,install,publication or authority.
