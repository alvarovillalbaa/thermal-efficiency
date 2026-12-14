# Audit revision 1.0.1

The first isolated audit reached the retained exclusion proof and
raised a TypeError because JSON arrays were passed as dictionary keys
to the inherited prefix verifier. The frozen auditor therefore could
not finish. See [the retained first failure](first-failure.json).

This revision reads the same pinned study and model. It converts the
JSON weight arrays to tuples before calling the frozen auditor. The
frozen method, result, proof, weight values and audit checks are
unchanged. The conversion provides hashable keys in the prefix table.
