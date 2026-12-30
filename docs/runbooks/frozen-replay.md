# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/thermal-efficiency" && cd "$work/thermal-efficiency"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/thermal-efficiency/tree/e00fded9f27e2764e91aa756cc5a4f435975668c) with tree `ac78b9441193ce0b1206d48cb240d769106cfa89`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [AGENTS.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/AGENTS.md) | [successors/source-layout-v2/originals/AGENTS.md.snapshot](../../successors/source-layout-v2/originals/AGENTS.md.snapshot) |
| [docs/references/acceptance.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/references/acceptance.md) | [successors/source-layout-v2/originals/docs/references/acceptance.md.snapshot](../../successors/source-layout-v2/originals/docs/references/acceptance.md.snapshot) |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/02-interface-contracts.md) | [docs/provenance/02-interface-contracts.md](../../docs/provenance/02-interface-contracts.md) |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/03-execution-plan.md) | [docs/provenance/03-execution-plan.md](../../docs/provenance/03-execution-plan.md) |
| [docs/sources/EN-04-thermal-efficiency.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/EN-04-thermal-efficiency.md) | [docs/provenance/EN-04-thermal-efficiency.md](../../docs/provenance/EN-04-thermal-efficiency.md) |
| [docs/sources/archive-provenance.json](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/archive-provenance.json) | [docs/provenance/archive-provenance.json](../../docs/provenance/archive-provenance.json) |
| [docs/sources/references.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/references.md) | [docs/provenance/source-notes.md](../../docs/provenance/source-notes.md) |
