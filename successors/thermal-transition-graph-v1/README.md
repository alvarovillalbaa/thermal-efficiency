# Fixed-service thermal transition graph

Last updated: 2026-11-16

This additive EN-04 successor supplies a finite thermal action graph for joint
heat-pump/store/site-battery dispatch. It preserves the original heating plant
and all prior source, protocols and outcomes. The three 48-hour forcing schedules
are reused from the exact retained [v1 producer payload](../thermal-response-exchange-v1/results/producer.json).
They remain exploratory invented worlds for one physical asset, with no new
measured or independent confirmatory units. The failed surrogate is unused.

The [protocol](protocol.json) fixes seven thermal-stock states, 0–6 kWh, and all
49 source/target attempts per hour: 3 × 48 × 49 = 7,056. Every invalid attempt
remains visible with rejection reasons and derived diagnostics. A valid local
edge supplies the same target-reaching useful heat at fixed 20°C. It is not a
complete service trajectory, and its derived action is not an executed command.

With one-hour steps, `c,d=store_action(E,E',1)` uses the original standing loss
and conversion efficiencies. Required production is `Q_required+c-d`. The
heat pump supplies up to its original rating, then resistance backup; negative
production is refused. Flow, COP, backup, controls and pump/fan electricity use
the original equations. Positive-stock self-loops must replenish the 1% standing
loss: they are not zero-power idle transitions. Controls consume 0.02 kW always;
pump/fan consume another 0.20 kW only while heat-pump/backup production is active.
The [original model boundary](../../docs/references/model.md) remains authoritative.

Exact RC response verifies each local endpoint from 20°C. No temperature lattice,
setback, cooling, heat recovery, actuator delay, new dynamic law or hidden
commitment state is added. Only a contiguous 48-edge path starting and ending
with zero thermal stock can meet the thermal path obligation. The downstream
site-bus model must deliver all requested electricity throughout every quarter
hour; otherwise the nominal thermal-service claim is withheld. No partial-power
temperature or intermediate comfort response is invented.

The JSON schema identifier is `en04-thermal-transition-graph/1.0.0`. Top-level
`protocol`, source bindings, units, path requirements and complete denominators
bind `cases`. Each case retains the full unchanged plant/scenario, hardware hash,
forcing hash and stable asset/control identity. `hours` has 48 ordered records:

```
hour_index, start_utc, end_utc, forecast_issued_utc, outdoor_c, internal_kw,
cop, required_useful_heat_kw, price_eur_kwh, edges
```

Each `edges` array has 49 records ordered by integer `source_state`, then
`target_state`. Stocks are decoded explicitly in `source_store_kwh` and
`target_store_kwh`. Full original `action` fields, electrical/useful heat,
storage losses, computed stock and RC endpoint, heat/environment balances,
`valid`, ordered `rejections`, and `original_validation_error` remain available.
`edge_id` is the canonical SHA-256 of that edge excluding the ID itself. A raw
computed stock endpoint can differ from its integer target by floating roundoff;
the discrepancy remains visible and is bounded by the registered tolerance.

The graph uses all invented schedules known at t0. It establishes neither
forecast accuracy nor uncertain-weather control. EN-05 independently reconstructs
the data without importing this producer; EN-03 joins only admitted compatible
edges to its battery states. No downstream package is imported here. Source/data
hashes bind local calculations; they do not authenticate physical inputs, Python
bytecode/import state, rights or operating authority.

Targeted checks from the repository root, using an existing compatible Python:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:successors/thermal-transition-graph-v1 python3 -B -m unittest discover -s successors/thermal-transition-graph-v1/tests -q
```

The CLI requires a reviewed `freeze.json` before first registered capture and
refuses existing output paths. No full graph has been captured or frozen yet.
The one-hour authored analytic fixture used for development is not a registered
study outcome. The [development checkpoint](development-checks.json) records
nine focused checks and preservation boundaries. Original validation receipts
can be reused only after their source bindings are confirmed unchanged.
