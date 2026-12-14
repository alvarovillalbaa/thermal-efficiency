# Continuous zone inertia and causal event caps

The additive [EN04 successor](../../../../successors/causal-zone-envelope-v1/README.md) resolves all six registered minimum-cap cases in the declared RC model. It keeps temperature continuous, observes only current forcing before each command, and proves feasibility for every allowed future disturbance sequence. The old fixed-20 C graph and fitted-surrogate failures retain their original meaning.

The service contract is 19.5–20.5 C throughout 48 hours, starting at 20 C and recovering exactly 20 C mathematically at hours 44 and 48. There is no checkpoint reset or omitted tail. The dedicated 6 kWh source store is explicitly disabled; zone inertia supplies the thermal inventory. All hardware values and three reused weather schedules are invented. Box cases permit outdoor deviations of ±1 K and internal-gain deviations of ±0.2 kW at every quarter, with no probability interpretation. See the frozen [protocol](../../../../successors/causal-zone-envelope-v1/protocol.json) and [derivation](../../../../successors/causal-zone-envelope-v1/reference.md).

## First registered result

The total plant-electric cap applies only during the first day's hours 18–20. Outside that event the model allows 13 kW, which saturates this plant's capacities. A certified bracket excludes its lower endpoint and includes its upper endpoint; each nonzero bracket is only 0.000099029541015625 kW wide.

| Source regime | Disturbances | Minimum event cap, kW |
| --- | --- | --- |
| Mild | Nominal | 0.02, exact standby floor |
| Mild | Box | (0.274604949951171875, 0.2747039794921875] |
| Cold | Nominal | (0.874822998046875, 0.874922027587890625] |
| Cold | Box | (1.037726593017578125, 1.03782562255859375] |
| Warm | Nominal | 0.02, exact standby floor |
| Warm | Box | 0.02, exact standby floor |

Standby still consumes controls electricity. Positive useful heat draws an additional 0.20 kW of auxiliaries plus conversion electricity. Although useful heat under an upper cap forms a continuous interval, electrical power between standby and the active branch is not freely dispatchable.

The [compressed first capture](../../../../successors/causal-zone-envelope-v1/results/study.json.gz) retains every cap query, inner/outer kernel and all 48 policy executions: 9,216 quarter-hour rows and 24 capped/uncapped pairs. These four realized path labels illustrate execution; the backward kernel induction supplies the universal disturbance proof. Nominal labels repeat identical forcing and are not independent samples.

All finite executions retain strict comfort over their entire carried endpoint enclosures. Their maximum checkpoint/viability residual is 3.2e-77 C and maximum zone-energy residual is approximately 2.50e-78 kWh, below the declared numerical support of 1e-40. These are arithmetic diagnostics. Exact singleton checkpoints belong to the mathematical certificate; finite states are never snapped to 20 C.

## Energy and auxiliary accounting

The [independent report](../../../../successors/causal-zone-envelope-v1/results/independent.json) retains compressor, backup, controls, active auxiliaries, ambient heat, useful heat, internal gains, signed envelope exchange and zone stock changes for pre-event, event, recovery and tail windows. The [data-only summary](../../../../successors/causal-zone-envelope-v1/results/summary.json) reconciles 1,920 phase-ledger fields without importing or rerunning a model.

Relative to the corresponding uncapped finite policy, total 48-hour electricity decreases in 15 retained pairs, increases in eight and ties in one. Mild nominal changes by about −0.402358 kWh; cold nominal changes by +0.002955 kWh. Box-case signs can differ by realized path. Both policies use the same comfort band, current information, hardware and terminal obligations. These are modeled policy responses, with no energy-optimum or equipment-efficiency claim and no inference from the pair counts.

The finite extension conservatively buffers accumulated arithmetic uncertainty. Across all software slots, 96 strictly positive heat commands below 1e-40 kW retain 4.8 kWh of active auxiliary electricity. They occur in four warm-box slots: the warm/high path has 32 such commands per arm and the alternating path has 16 per arm. Counts and charges match between the affected paired arms, but affect absolute energy. No exactly zero midpoint preference was turned into positive heat. The audit threshold only labels commands; it never filters them or changes their auxiliary branch. Physical cycling and minimum stable output remain unmodeled.

## Verification and retained history

The [nine-file seal](../../../../successors/causal-zone-envelope-v1/freeze.json) preceded the first six-case solve. Primary results and the independently reconstructed report reproduce byte for byte on Python 3.12.14 and 3.11.16. The independent Decimal110 implementation passed 358,199 comparisons across all six cases, 48 slots and 24 pairs, with zero errors. It never imports the primary solver.

Before the seal, both runtimes passed 18 core tests, ten mock-driver checks, 34 independent self-checks and 2,805 authored adapter comparisons. The [peer review](causal-zone-prefreeze-peer-review.json) preserves the earlier checker weakness and the distinction between direct observations and inference; the valid boundary case now passes and the narrowed-obligation forgery is refused. One FND envelope and three actual tamper refusals establish byte-reference integrity separately from the mathematics. The [owner receipt](causal-zone-envelope-v1-verification.json) binds the evidence.

The original 22 tests and complete 1,296-row/31,104-interval verifier passed via the same read-only verification function. Its historical receipt was preserved. The [additive metadata correction](causal-zone-native-baseline-ns-correction.json) recovers exact nanosecond strings from retained pre/post raw logs; the original rounded-numeric receipt remains unchanged.

## Remaining boundary

This is a new service formulation on reused authored worlds, with zero physical observations. It does not validate equipment, identify building parameters, establish sensed-state robustness, authorize operation or demonstrate a real efficiency gain. The [storage gate](../../../../../docs/results/2026/11-17/zone-inertia-storage-gate.json) left source export and fresh-install execution pending; no environment or dependency was installed.

Downstream EN05/EN03 reuse must first admit temperature state, causal information, disturbance bounds and both recovery obligations. The event cap alone cannot replace the old fixed-temperature/storage graph. Empirical C/H identification, COP and auxiliary measurements, cycling limits, sensor error and within-quarter disturbances remain separate research work.
