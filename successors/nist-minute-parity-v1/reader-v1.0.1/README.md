# Auxiliary-column reader correction 1.0.1

The first frozen capture rejected the real minute schema before producing a
comparison matrix. Its [freeze](../freeze.json), code and
[failed receipt](../../../docs/results/2026/11-21/nist-minute-parity-first.json)
remain unchanged. Minute CSVs also carry DayOfWeek and TimeStamp_Count.

This [deviation](deviation.json) admits exactly those two auxiliary columns,
preserving their complete literal values and source stream hash. Only the
original ten HVAC channels enter the unchanged hypotheses. No valid-minute
or service interpretation is assigned to the auxiliary fields. The original
comparison/numerical arithmetic and its separate audit are reused through
pinned parent modules. Twenty-four original controls and two auxiliary
regressions run on each runtime.

Read the unchanged [scientific protocol](../protocol.json),
[reference](../reference.md), corrected [freeze](freeze.json),
[study](results/study.json), [audit](results/audit.json), and
[findings](../../../docs/results/2026/11-21/nist-minute-parity-findings.md).
No reused case becomes independent confirmation; empirical admission remains HOLD.
