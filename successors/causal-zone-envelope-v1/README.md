# Causal zone-inertia envelope v1

This additive EN04 study keeps zone temperature as a continuous state and asks for the minimum first-day 18–20 h electrical cap under a declared comfort band and causal forcing information. It retains exact mathematical recovery at 44 and 48 h, all electrical auxiliaries and zero dedicated-store stocks. The original fixed-20 C studies and their negative outcomes remain unchanged.

Read the [card](card.json), complete [matrix](matrix.json), [protocol](protocol.json) and [mathematical reference](reference.md). Six case attempts cross three reused invented weather schedules with nominal and bounded disturbance assumptions. The new service contract permits 19.5–20.5 C at all times; it does not reinterpret deferred fixed-target heat as an efficiency improvement.

Inward/outward continuous-state viability intervals distinguish certified feasible, certified infeasible and numerically unresolved cases. A causal policy sees the current held disturbance before acting and never sees future realizations. Forty-eight scheduled rollout slots compare capped and uncapped policies on four illustrative realized paths. They retain errors/unavailable policies and are not independent samples or the universal-feasibility proof.

The runtime is offline and Python standard library only. Results use deterministic gzip JSON to retain complete traces and certificates without large audit copies. Freeze source, inputs, tests and protocol before the first six-case main solve. Replays establish numerical reproducibility; physical calibration, humidity/ventilation, cycling limits, realistic sensing, control authority and source-export execution remain open.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=successors/causal-zone-envelope-v1 python3.12 -B -m unittest discover -s successors/causal-zone-envelope-v1/tests
# From this stage directory, use the externally recorded freeze digest:
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --capture --freeze-sha256 SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --check --freeze-sha256 SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 -B independent_check.py --capture --freeze-sha256 SHA256 --study-sha256 COMPRESSED_STUDY_SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 -B independent_check.py --check --freeze-sha256 SHA256 --study-sha256 COMPRESSED_STUDY_SHA256
```

Downstream EN05/EN03 reuse must retain temperature state, information order, full disturbance set and recovery obligations. Independent interval power ranges would lose these dependencies. No downstream dispatch, real-plant operation, dependency installation or new environment is performed here.
