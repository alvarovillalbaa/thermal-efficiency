# NIST hourly HVAC intake preparation

Last updated: 2026-11-19

Status: **HOURLY_DATA_NOT_ACQUIRED**. Five registered curl preparation requests
failed DNS. The web adapter separately refused CSV/DOCX/XLSX MIME types; an
explicit Node metadata recovery also failed ENOTFOUND. Every first terminal
outcome is retained in [the preparation receipt](../../docs/results/2026/11-19/nist-hvac-preparation.json)
and [Node receipt](../../docs/results/2026/11-19/nist-hvac-node-metadata.json).
Zero-byte header files are failed transport outputs, not source coverage.

Read-only GitHub discovery found official repository usnistgov/netzero at
commit6af467960f12f6ae444125e961522b2a03dca232 and tree
53e07070490e09685bedd56ad0512d3d760adba8, with121entries. It contains the
website and publisher hash list, not the hourly measurement bodies. Those
objects were inventoried; no dataset body was acquired through GitHub.

The separate [reported-table study](../reported-heatpump-v1/README.md) uses
explicit normalized transcriptions of a primary NIST publication. It does
not recover the hourly files or establish their bytes,metadata,checksums,
missing-value pattern or measurement uncertainty. Any later recovery must
preserve these failures and record its own exact source/version and outcome.
No original hourly performance result or native validation is claimed here.
