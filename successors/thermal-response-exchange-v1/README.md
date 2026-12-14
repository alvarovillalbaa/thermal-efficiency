# Thermal response exchange v1

Last updated: 2026-11-16

This is the EN-04 producer in a substantive EN-04 → EN-05 → EN-03 study:
**does thermal event relief survive complete plant service, 24-hour rebound
and site-bus constraints?** It uses the unchanged original heating plant,
including its exact one-zone RC response, 6 kWh thermal store, loss/efficiency,
equipment map, flow, backup and auxiliary electricity. The failed surrogate is
not used. All inputs remain invented and equipment validation remains absent.

[Protocol](protocol.json) fixes three alternative outdoor forcings for **one
physical asset**, a continuous 48-hour horizon, a two-hour event at hours 18–20,
24-hour recovery through hour 44 and the complete horizon through hour 48. Both
arms have the same hardware, useful service, initial inventory and terminal
obligation: the previously tuned rule (0.36 EUR/kWh, 1 kW charge) versus the
original predictive planner on its 1 kWh store-state lattice. A registered
event-only compressor-off diagnostic is retained separately. No failed case
may be removed or tuning changed after first results.

Every invented forcing, tariff and future schedule is explicitly available at
the horizon start to both arms. This is a **scheduled-input/oracle condition**,
not a measurement of forecast accuracy or uncertain-weather deployment. The
setpoints have exact applicable UTC intervals. Physical identity and control
ownership stay stable across the alternative scenarios; scenario IDs are not
additional dispatchable assets or independent measured specimens.

In an existing Python environment, after reviewed source is locally sealed:

```sh
PYTHONPATH=src:successors/thermal-response-exchange-v1 python3 -m unittest discover -s successors/thermal-response-exchange-v1/tests -q
PYTHONPATH=src:successors/thermal-response-exchange-v1 python3 successors/thermal-response-exchange-v1/producer.py --out successors/thermal-response-exchange-v1/results/producer.json
```

The CLI refuses overwrites and requires `freeze.json` to match source/tests and
the protocol before a first study. It writes a deterministic domain payload
and an FND-01 0.1 artifact sidecar named `producer.json.artifact.json`; the
sidecar binds the **raw payload bytes**. Internal IDs/canonical digests are
different fields. The output contains the full model/scenario, actual commands,
six original simulator responses and three explicit clipping programs. Runtime
timing is omitted from the scientific response. EN-05 independently recomputes
the command response; no sibling package import is required.

The original main freeze and source bytes are pinned. Loaded successor-source
drift is refused before production. File/source hashes assume a trusted Python
interpreter/import environment; they do not authenticate bytecode, data origin,
equipment parameters or physical operation. No source-export copy, environment,
provider or actuator is created. Original studies and negative results remain.

This model omits humidity, infiltration, defrost and qualified equipment maps;
hourly service and temperature assertions are conditional on its equations.
Parameter/model uncertainty remains unquantified, with no probability or new
independent physical evidence. The handoff admits complete trajectories, not
an independently recombinable box of interval power bounds.

The retained [first producer payload](results/producer.json) contains all nine
programs. The downstream independent replay admits both matched programs in
all three forcings. Event-only clipping lowers modeled temperature and fails
the complete service/state obligation; no missing tail is filled with nominal
data. See the [owner receipt](../../docs/results/2026/11-16/thermal-response-exchange-v1-verification.json)
and the [EN-05 findings](../../../demand-flexibility/successors/thermal-offer-exchange-v1/README.md).
This is one completed model-comparison slice; it does not close the broader
research objective or establish physical equipment validity.
