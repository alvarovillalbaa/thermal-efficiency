# Reported heat-pump accounting v1

This is a published-table accounting benchmark, separate from EN04's invented
equipment maps. It asks how pooling, monthly selection and resistance-energy
boundaries change reported heat-pump mode ratios. It does not calibrate a model.

- [Protocol](protocol.json), [source review](source-review.json) and
  [boundary/reference notes](reference.md).
- Two normalized transcriptions: [PMC metric rows](table6-pmc.tsv) and
  [NIST PDF text month rows](table6-pdf.csv). They contain the same168 selected
  printed cells from Table6, one facility and two reported test periods.
- [Source binding](source-binding.json) and [freeze](freeze.json) precede the
  first complete automated matrix, after source exposure and informal arithmetic.
- [Exact first report](results/study.json), [independent reconstruction](results/audit.json)
  and [findings](../../docs/results/2026/11-19/nist-hvac-findings.md).
- [Failed hourly intake](../nist-hvac-intake-v1/README.md) is preserved separately.

The two transcriptions share one assessor. Neither contains original publisher
HTML/PDF bytes; no hourly dataset was acquired. Independent human source review,
rights review and physical validation remain pending. The four pooled ratios
use reported months without missing-data proration; they are not complete-year
SPF, whole-building efficiency, causal cross-year savings or compressor-only COP.

Run `study.py capture --freeze-sha256 HASH` once, then `audit.py capture
--freeze-sha256 HASH --study-sha256 HASH`. Subsequent `replay` commands require
the original study pin and, for the auditor, audit pin. All capture writes are
exclusive. Tests cover small authored inputs; the complete source matrix is run
only after freezing. No dependencies or environments are installed.
