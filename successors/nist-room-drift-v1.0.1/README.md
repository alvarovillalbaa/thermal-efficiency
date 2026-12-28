# NIST room-temperature drift study

The [protocol](protocol.json) corrects the HVAC source hash and
retains the [registered comparison](../nist-room-drift-v1/README.md).
The [deviation record](deviation.md) links the failed input check.
The indoor and outdoor measurements stay with the
[original acquisition](../nist-room-drift-v1/acquisition.json).

Replay this version from its own directory.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
