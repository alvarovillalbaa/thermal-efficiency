# Chronological surrogate evaluation v2.1

Last updated: 2026-11-16

The frozen v1 evaluator checks that a holdout group was absent from training,
but accepts undeclared groups, duplicate/reordered intervals and inconsistent
durations or state resets. Its rollout follows supplied row order. This
successor validates the complete registered trajectories before fitting or
evaluation. The v1 source, protocols, calibration and main outcomes stay intact.

From the repository root:

```sh
PYTHONPATH=src:successors/chronological-surrogate-v2 python3.12 -m unittest discover -s successors/chronological-surrogate-v2/tests
python3.12 successors/chronological-surrogate-v2/assess.py --check
```

For new offline work, import `fit_surrogate` and `evaluate_surrogate` from
`surrogate_v2` with that same `PYTHONPATH`. The fitter uses the existing Euler
one-zone RC equations. It retains the protocol's registered holdout groups,
thresholds, provenance and calibration-data digest in a new `0.2.1` model record.
The complete protocol and fitted model are hashed; evaluation rejects changed
criteria, coefficients or metadata and returns model, protocol, training and
holdout hashes. These identify records, rather than certifying their origin.
Legacy models require refitting with an explicit protocol; holdout membership
cannot be reconstructed from the old model alone.

Both stages require every registered group and reject unknown groups. Within
each group, intervals must be ordered, unique and contiguous, with explicit
UTC bounds, positive duration matching `dt_h` within 1e-9 h and next/start
temperature continuity within 1e-9 degC. Different independent groups may
interleave, provided each group's own ordering is valid. Calibration intervals
end at or before the cutoff; holdout intervals start at or after it. Inputs,
targets, RC coefficients, thresholds and domain limits must be finite. Gaps,
state resets and irregular observations require a separately declared model
and protocol; this evaluator never silently repairs them.

The [exploratory correction protocol](protocol.json) reuses already observed
synthetic training and holdout rows. [Recorded results](results/assessment.json)
retain the original assessment alongside the strict assessment and seven
rejection challenges. The [baseline verification](results/baseline-verification.json)
also reproduces all 1,296 frozen runs (31,104 intervals) exactly, with maximum
normalized Decimal conservation residual 9.85e-16; the frozen calibration replay
passes independently. Error aggregation and pre-fit tolerances are unchanged;
rows are numerical intervals, not independent physical specimens. Input hashes
identify supplied records; they do not certify authenticity or rights.

`passes_registered_tolerances` describes only those synthetic error criteria.
The actual retained surrogate still fails its dynamic holdout tolerance.
Every output states `control_authority: none`. This correction supplies no
fresh holdout, empirical validation, building transfer or plant qualification.

Independent review found that the first exploratory v2 implementation allowed
thresholds to change while retaining the old protocol hash. Its source and
first result remain in [the initial source archive](history/unbound-v2-source.tar.gz)
and [initial assessment](history/initial-assessment.json). Version 2.1 closes
that provenance gap; the original fitted equations and failed dynamic tolerance
are unchanged. This is a correction after observed outcomes, not new confirmation.
