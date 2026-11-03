# Physical boundary and intended use

Last updated: 2026-11-04

All inputs are invented. The independent output is an offline simulation SDK,
comparison report and conditional trajectory envelope for engineers developing
their own validated equipment models. No measured equipment catalog was acquired.

The one-zone building has capacitance C [kWh/K], conductance H [kW/K], weather
and internal gains. Its continuous equation is C dT/dt = H(Tout-T)+gains+Qh-Qc;
each interval uses the exact constant-input solution. Occupancy is explicit.
Humidity, ventilation, infiltration and defrost physics are omitted. Heating and
cooling maintain 20°C and 24°C targets within ±0.5 K occupied bands. Initialization
is the declared target state, with zero warm-up for an analytical fixture;
every arm receives the identical initial energy. This is not real-building warm-up.

The process load is a 60/45°C water loop with a separate 7/12°C cooling service.
Q = mass flow × 4.18 kJ/(kg K) × temperature difference. Service includes heat
rate and supply/return conditions; product quality and throughput chemistry are
unmodeled. Insufficient heat/cooling is an explicit shortfall, not a cost penalty.
Maps are bilinear, bounded and hypothetical; 60°C is supported by this invented
map only. Map bounds never imply a vendor capability. Each compressor circuit
has its own 16 kW thermal rating. Resistance backup supplies at most 6 kW heat;
there is no backup cooling.

The boundary includes compressors, pumps, fans, controls, resistance backup and
storage. Pump/fan/control electricity becomes heat outside the useful service
volume. Net environmental exchange is signed positive for absorbed heat.
Heat-recovery mode sends part of the cooling condenser rejection Qc+Pc to the
heating loop, using the cooling map at the hot-loop condensing temperature.
The remainder is rejected; recovered heat displaces heating production and is
never a second electrical input. Heating and cooling COP each use the complete
electrical denominator and have separate numerators; they are not additive
whole-system efficiency measures. Recovery raises cooling compressor demand.

The store contains positive heating energy or positive *cooling potential*,
depending on the use case. E' = E(1-loss×dt)+eta_c×charge×dt-discharge×dt/eta_d.
Trace storage losses include conversion and standing losses; cooling potential
has a negative sign in the signed heat balance. Initial/terminal energy is
explicit. A nonmatching terminal state makes a comparison infeasible. Hourly
inputs are interval averages; kW×h = kWh. Exact RC environmental integration
and both storage endpoints are retained for independent conservation checks.

Controllers share the same forecast vintage and service targets. The rule uses
a default 0.18 EUR/kWh charge threshold, 2 kW charging and a final six-hour
recovery window. The main comparison uses the pilot-tuned 0.36 EUR/kWh threshold
and 1 kW charging; all 54 candidate evaluations are retained. These choices do
not imply optimum commercial tuning. Predictive control minimizes total cost via
finite-state dynamic programming over 1 kWh storage nodes. It has the same map,
capacity, electricity prices and forecast inputs; the finite grid is a declared
restriction. If no path exists it falls back to the rule. No forecast is inferred
from realized future data: synthetic forecasts are explicitly issued at horizon
start; the nominal fixtures deliberately assume perfect exogenous forecasts.

Sensor bias affects observed zone state; map error affects actual compressor
electricity; one-interval actuator delay affects compressor commands. Domain
rejection stops compressor/storage and applies bounded heat backup. Failures,
unserved energy and terminal recovery remain in all ledgers. Compressor starts
are hourly start events, not measured high-frequency cycling. Recovery time is
the span from first to last violation plus its next recovery interval; null
means violation persists at horizon end. Defrost/backup dynamics are not modeled;
backup energy itself is represented and tested.

`comfort_kh` uses the end-of-interval temperature deviation times interval hours,
an hourly rectangular estimate. It is not the exact continuous discomfort
integral or a BOPTEST-comparable KPI. Nominal trajectories hold the fixed target
through each constant-forcing interval; fault-period discomfort needs finer
sampling before quantitative application outside these fixtures.

The synthetic surrogate fits a one-node RC equation against a separately coded
two-node teacher. Chronological groups are disjoint. Thresholds are fixed before
fitting based on the 0.5 K comfort margin and 16 kW capacity; rejected surrogates
are not used for control. The higher-order teacher is a numerical reference,
not independently validated physical evidence or an EnergyPlus/BOPTEST run.

ThermalEnvelope exports full dynamics, source hashes, initial state, terminal
obligation and a witness. `validate_trajectory` checks the entire sequence.
Interval power bounds alone do not establish feasibility. A downstream consumer
must preserve asset/control ownership, forecast validity, service and recovery;
composition and dispatch in EN-05/EN-03 remain those repositories' work.
