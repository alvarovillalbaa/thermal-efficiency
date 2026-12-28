# EN-04 frozen room forecast transfer

Replay the frozen Year 1 forecasts on Year 2 of the same NIST residential test
facility under assumed observation delays of zero, one and two extra hours.
Compare February through June in both years and keep the full test partitions.
The Year 1 partition spans January through June, while Year 2 spans twelve months.

The [protocol](protocol.json) defines the estimands, screening, clock and
interpretation. The [acquisition record](acquisition.json) lists the received
body identities and the differences from the older published digests.
The earlier fits and observation model are available in the
[latency study](../nist-room-latency-v1/README.md).

From this directory, run `python3 -B run.py replay --freeze-sha256 SHA256` using
the independently recorded freeze pin in the
[verification receipt](../../docs/results/2026/11-25/nist-room-transfer-verification.json).
The replay uses the Python standard library and the pinned local source bodies.
