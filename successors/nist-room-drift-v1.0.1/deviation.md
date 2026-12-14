# Source-pin correction

The first invocation stopped at the HVAC input hash check. The
protocol contained a 61-character transcription of the SHA-256 value.
This version uses the 64-character hash already present in the
publisher's index. Both the index and the original file agree with
the corrected digest. The study had not parsed or scored any
observation when it stopped.

The source files, eligibility rules, split, models and scoring code
stay in the original frozen stage. This version binds them by hash
and writes the first numerical artifacts to its own results directory.
[Original freeze](../nist-room-drift-v1/freeze.json) ·
[First refusal](../../docs/results/2026/11-25/nist-room-drift-first.json)
