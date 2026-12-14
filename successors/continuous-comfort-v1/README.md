# EN-04 continuous comfort v1

An additive metric successor for the exposed main-v2 held-command trajectories.
It replaces no original source, status, metric or result. Read the
[registration](protocol.json), [equations](reference.md) and
[source bindings](source-contract.json).

864 heating/cooling rows receive continuous occupied discomfort, violation
duration, peak deviation, carried temperature and a signed zone energy balance.
432 process rows remain explicitly not applicable. An independent Decimal80
analytic-root implementation checks the directed primary integration.

Use existing Python3.11/3.12 with bytecode disabled:

```sh
python -B -m unittest discover -s successors/continuous-comfort-v1/tests/unit
python -B successors/continuous-comfort-v1/study.py seal
python -B successors/continuous-comfort-v1/study.py capture --freeze-sha256 HASH
python -B successors/continuous-comfort-v1/study.py audit --freeze-sha256 HASH --study-sha256 HASH
python -B successors/continuous-comfort-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python -B successors/continuous-comfort-v1/study.py audit-replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

First writes are exclusive. Frozen changes require a successor version; failures
and unresolved gates stay retained. These are authored-model functionals on
exposed data, not new physical or holdout evidence. No installation, source
export, publication or operation is authorized by these commands.
