# Literal-second reader correction 1.0.2

Two failed frozen captures remain: the original omitted auxiliary columns;
reader1.0.1 then refused source timestamps not aligned to UTC minute starts.
The [deviation](deviation.json) retains both freezes and failure receipts.

This reader preserves literal whole seconds and cadence changes. It selects
the same start/end hourly windows without rounding timestamps, and counts
occupied clock-minute bins separately from source records. Auxiliary columns
remain fully retained and uninterpreted. Every original temperature map,
numerical envelope,missing policy and target stays unchanged. Subsecond
timestamps are refused rather than truncated. Twenty-nine controls cover
the original arithmetic,auxiliary schema and phase/cadence behavior.

Read the [original protocol](../protocol.json), [source manifest](../source/manifest.json),
[freeze](freeze.json), [study](results/study.json), [audit](results/audit.json),
and [findings](../../../docs/results/2026/11-21/nist-minute-parity-findings.md).
The original reference's minute-grid assumption is superseded by the explicit
literal-second clock admission above. No physical clock/unit calibration,
source repair,independent confirmation or empirical admission is established.
