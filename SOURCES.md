# Study sources

## Study inputs

The [original specification](docs/provenance/EN-04-thermal-efficiency.md) records the proposed scope. Use the [current research unit](docs/research/thermal-efficiency/README.md) to distinguish proposed questions from measured outcomes.

- [01-research-method.md](docs/provenance/01-research-method.md)
- [02-interface-contracts.md](docs/provenance/02-interface-contracts.md)
- [03-execution-plan.md](docs/provenance/03-execution-plan.md)
- [archive-provenance.json](docs/provenance/archive-provenance.json)
- [Original source notes](docs/provenance/source-notes.md)

## Publication evidence

The [publication review](docs/results/2026/12-14/publication.json) records the source comparison and its limits. The [portable records](docs/results/2026/12-14/portable/README.md) are derivatives for review. Keep the original inputs for replay. See the [additional provenance review](docs/results/2026/12-14/additional-review.md). See the [observed rerun records](docs/results/2026/12-14/observed-rerun/).

## Portable verification records

These entries locate review copies in the published JSON. Match the source field to the original path below. The digest identifies the original file, before machine-specific paths were replaced.

### corner-comfort-verification

- Source `docs/results/2026/11-24/corner-comfort-verification.json`
- [Portable record](docs/results/2026/12-14/portable/11-24.json)
- Original SHA-256 `74a115118ff9cf14188432c43ec0c0a317cfcebb8c0193f06cf1c589084f5329`

## Frozen evidence

The [replay guide](docs/runbooks/frozen-replay.md) maps the original inputs to their current locations. Historical paths and hashes in receipts refer to the [published snapshot](https://github.com/alvarovillalbaa/thermal-efficiency/tree/e00fded9f27e2764e91aa756cc5a4f435975668c).

The [v2 input map](successors/source-layout-v2/bindings.json) binds the current files to the published names. The [frozen inventory](successors/source-layout-v2/inputs.sha256) lists the expected bytes for each entry.
