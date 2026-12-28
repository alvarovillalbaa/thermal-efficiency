# Constant thermal parameter boxes

Version `en04/parameter-box/1.0.0`, 2026-11-22. The
[derivation](reference.md) converts the accepted arbitrary net-heat comfort
certificate into a closed sufficient region for constant C/H uncertainty.
The same 48-hour heat tape, weather phases and initial bands remain.

All 324 cases and 5,832 registered box roles remain: 218 whole-box comfort
certificates, 88 periodic-mean refutations, 90 unresolveds and 5,436
projections of the 302 old nominal failures. All 22 nominally admitted
cases certify joint +/-0.1% C/H boxes; 20 certify +/-1% conductance alone.
These are sufficient regions in the authored model, not measured uncertainty
or maximal actual parameter tolerances.

The [findings](../../docs/results/2026/11-22/parameter-box-findings.md),
[protocol](protocol.json) and
[owner receipt](../../docs/results/2026/11-22/parameter-box-verification.json)
record scope and proof limits. First capture/audit, both complete Python
3.11/3.12 replays, 24 controls per runtime, 32 complete-report refusals,
ten FND artifacts and six native checks pass. Four exact tables retain
6,205 rows/120,613 cells. Parent continuous covers are pinned premises,
not claimed as new continuous-cover replays.

Run `study.py capture|replay --freeze-sha256 HASH` and
`audit.py capture|replay --freeze-sha256 HASH --study-sha256 HASH`, adding
`--audit-sha256 HASH` on audit replay. Frozen science and first outcomes
are immutable. Physical calibration, variable-capacity energy terms,
equipment qualification and downstream admission remain open.
