# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/thermal-efficiency/tree/e00fded9f27e2764e91aa756cc5a4f435975668c) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 8 files below byte-identical at their registered paths. For example, [this study record](../../successors/compressor-cycle-v1/source-binding.json) pins [docs/sources/EN-04-thermal-efficiency.md](../../docs/sources/EN-04-thermal-efficiency.md). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [AGENTS.md](../../AGENTS.md)
- [docs/references/acceptance.md](../../docs/references/acceptance.md)
- [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md)
- [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md)
- [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md)
- [docs/sources/EN-04-thermal-efficiency.md](../../docs/sources/EN-04-thermal-efficiency.md)
- [docs/sources/archive-provenance.json](../../docs/sources/archive-provenance.json)
- [docs/sources/references.md](../../docs/sources/references.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/thermal-efficiency/archive/e00fded9f27e2764e91aa756cc5a4f435975668c.tar.gz).

~~~sh
set -eo pipefail
revision=e00fded9f27e2764e91aa756cc5a4f435975668c
test "$(git rev-parse "$revision^{tree}")" = "ac78b9441193ce0b1206d48cb240d769106cfa89"
stage=$(mktemp -d)
git archive --format=tar --prefix=thermal-efficiency/ "$revision" | tar -xf - -C "$stage"
cd "$stage/thermal-efficiency"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 1,382 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/01-research-method.md) | [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/02-interface-contracts.md) | [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md) | 0f63455ea2dc622dcb3ea37f90b3dc419acb79120f09c9a920577dc908d68499 |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/03-execution-plan.md) | [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md) | 53847ec5dfab0ce285f18b45ec6d4ddf0dfa150ff4a448a9abf910d7a1d08945 |
| [docs/sources/EN-04-thermal-efficiency.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/EN-04-thermal-efficiency.md) | [docs/sources/EN-04-thermal-efficiency.md](../../docs/sources/EN-04-thermal-efficiency.md) | a6ea7c80460fba3b3e73044c802eb5bfaa6a5db1a8ed66ed9e73e5e1b4924a96 |
| [docs/sources/archive-provenance.json](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/archive-provenance.json) | [docs/sources/archive-provenance.json](../../docs/sources/archive-provenance.json) | 01b7ce04bcb169d1936cf63e9e549f08e49f32eef2a3847a5cf5876efc1212d4 |
| [docs/sources/references.md](https://github.com/alvarovillalbaa/thermal-efficiency/blob/e00fded9f27e2764e91aa756cc5a4f435975668c/docs/sources/references.md) | [docs/sources/references.md](../../docs/sources/references.md) | fe9c21b1b603bba6abe7ca6259dff6fc3736b6e20374ef55b506f42483e3151c |
