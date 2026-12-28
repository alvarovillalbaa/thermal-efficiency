# Causal zone-inertia envelope and proof boundary

This opt-in EN04 study changes the thermal-service formulation, not the original frozen studies. The [native model](../../src/thermal_efficiency/model.py) and [physical reference](../../docs/references/model.md) supply the one-zone equation, heating map, backup, flow and auxiliary laws. The older transition graph deliberately holds every interval at 20 C. Here temperature remains a continuous state inside 19.5–20.5 C throughout the full 48 hours, with 20 C checkpoints at 44 and 48 hours.

All building, equipment and forcing values are invented. Three retained hourly schedules are split into four identical quarter-hour holds; no weather interpolation or new observation is asserted. The registered uncertainty boxes add independent stagewise choices of up to 1 K outdoors and 0.2 kW internal gains. These are adversarial sensitivity sets, not forecast distributions, calibrated errors or independent physical samples.

## Dynamics, information and service

For held outdoor temperature o, internal gains g and useful heating q,

`C dT/dt = H(o-T) + g + q`, with C=5 kWh/K and H=0.2 kW/K.

For a quarter hour, a=exp(-H*dt/C)=exp(-0.01), b=(1-a)/H and

`T_next = a*T + b*(H*o + g + q)`.

Every held segment moves monotonically toward its equilibrium. If both endpoints are inside the comfort band, the entire segment is inside it. This argument requires held forcing and action; it does not certify arbitrary changes within a quarter. Perfect current-state and current-forcing observation occurs before the current action. Future realizations are unknown, while their bounds are known.

The policy obligation is causal: for every current disturbance, an admissible current action must reach a state from which the same obligation holds for every future disturbance. It is not enough to find a different clairvoyant whole trajectory for each complete disturbance sequence. Rectangular stagewise uncertainty is essential to the exact recursion. A persistent shared bias would require additional state or a conservative interpretation.

The dedicated store is disabled: capacity, stocks, charge and discharge are zero. This is an explicit counterfactual relative to the source exchange's 6 kWh store. The zone starts at 20 C, so preconditioning must be generated inside the study. Its 0.5 K thermal inventory scale is 2.5 kWh_th, not free initial energy or guaranteed event flexibility. The 44-hour checkpoint does not reset temperature; the remaining four hours and the 48-hour stock remain in the trajectory.

## Plant projection under an electrical upper cap

The fixed 35/30 C loop retains the native heating COP interpolation. At source temperatures -10, 10, 30 and 65 C, the COP is 2.4, 3.4, 4.2 and 4.5. It is increasing and exceeds one throughout the admitted domain. Heat-pump-first allocation minimizes electrical input for a given useful heat q:

`p(0)=0.02 kW`; for positive q, `p(q)=0.22 + min(q,16)/COP + max(0,q-16)`.

The 0.20 kW increment is active pump/fan demand; controls draw 0.02 kW even when off. Any strictly positive heat retains active auxiliaries, however small. No numerical zero threshold is allowed to change that branch. Flow is q/[4.18*(35-30)] kg/s, within the original 2 kg/s limit at the 22 kW thermal nameplate.

For cap P<0.02 there is no admissible action. For 0.02<=P<=0.22 only q=0 is admissible. Above 0.22, with v=P-0.22,

`Qmax(o,P) = min(16,COP(o)*v) + min(6,max(0,v-16/COP(o)))`, additionally bounded by flow.

Thus feasible heat under an upper cap is a continuous interval [0,Qmax], even though attainable electrical powers have a gap above standby. Exporting every power between standby and P as dispatchable would be incorrect. Continuous heat turndown, no cycling/minimum-runtime constraints and instantaneous held delivery are source-model assumptions.

The event cap applies only to indices 72–79, the first day's relative hours 18–20. Other quarters permit 13 kW. That cap saturates the native heat-pump/backup capacities throughout the admitted source domain; it is not a promise that maximum heating cures overheating. Full-cap feasibility must be tested before searching for a minimum cap.

## Continuous-state robust kernel

Given a next viable interval [L,U], the exact current predecessor is

`lower = max(19.5, (L-b*(H*o_low+g_low+Qmax(o_low,P)))/a)`;

`upper = min(20.5, (U-b*(H*o_high+g_high))/a)`.

An inverted interval is empty; an empty successor remains empty. Checkpoint nodes 176 and 192 intersect with the singleton {20}. For fixed observed forcing, reachable next temperatures form an interval. It intersects [L,U] exactly when its lower endpoint is no greater than U and its upper endpoint no less than L. Monotone COP makes H*o+g+Qmax increase with forcing, so the cold/low-gain corner controls the lower predecessor; the warm/high-gain corner controls the upper one. This remains valid across interpolation knots.

Backward induction therefore constructs a feedback policy for every allowed future disturbance sequence without a temperature or control lattice. After seeing the current forcing, the command must lie in

`[max(0,(L-a*T)/b-H*o-g), min(Qmax,(U-a*T)/b-H*o-g)]`.

The implementation prefers the registered target near 20 C within the intersection of this currently reachable region and the next viable interval. Merely projecting 20 onto the next kernel can request unreachable heat. Mathematical policy existence and finite-command residuals are distinct. Structural equilibrium T=o+g/H=20 permits exact zero heat without evaluating an uncertain exponential product. Otherwise an ambiguous command sign is unresolved, rather than converted to standby with an epsilon or hidden temperature snapping.

## Arithmetic certificates and comparison

The primary method bounds exp(+x) with an exact rational positive Taylor sum and a geometric remainder bound, then rounds decimal interval endpoints outward. For a sum through term n, the positive tail is at most the next term divided by 1-x/(n+2). With the admitted x=0.01 this supplies a narrow rigorous enclosure. Directed operations propagate inner and outer viability intervals. Stable inverse transitions can be written `T_eq + exp(x)*(next_T-T_eq)` to preserve structural zeros.

An inner kernel containing the declared initial point certifies mathematical feasibility; an outer kernel excluding it certifies infeasibility. Overlap caused by arithmetic enclosure yields an unresolved status. Bisection retains every query and a final infeasible lower/feasible upper cap certificate with width at most 0.0001 kW, or a standby-floor/saturated-cap conclusion. Increasing a cap only enlarges the heat set, justifying the monotone search. The independent checker uses higher-precision decimal exponential enclosures and its own reconstruction; numerical agreement is not equipment validation.

Four realized forcing paths per case—center, cold/low, warm/high and alternating corners—exercise the policy. They do not prove the universal disturbance claim; the kernel proof does. The uncapped comparison uses the same comfort band, disabled store, information and policy rule with 13 kW permitted during the event too. It is not a globally energy-optimal baseline. Report energy/rebound on identical realized forcing and terminal stocks without calling lower average temperature an equipment-efficiency improvement.

The finite rollout carries the entire outward temperature enclosure from one quarter to the next, including through both checkpoints. It never replaces that enclosure with the displayed midpoint. Where the next viable interval has room, inward command limits account for both current numerical endpoints. Exact singleton checkpoints may need a finite target evaluation with a reported residual. Continuous comfort still requires both whole endpoint enclosures to stay inside the declared band; the residual support does not relax comfort.

This conservative finite extension can require a tiny positive command to buffer a nonpoint numerical enclosure even when the displayed midpoint's desired heat is exactly zero. That action still draws the full active auxiliary increment. Report such commands and their auxiliary energy explicitly. Energy comparisons concern the emitted finite commands, with the same extension in both arms; they do not establish the ideal symbolic point-policy's energy. An exactly point-valued structural equilibrium remains off, and an ambiguous heat sign remains unresolved.

The complete zone ledger is `C*(T_end-T_start) = (g+q)*dt + H*integral(o-T)dt`. Exact held-input integration retains the signed envelope exchange. Plant conversion separately closes compressor + backup + source heat = useful heat; auxiliary electricity becomes heat outside the zone. Report pre-event, event, recovery and tail energy, temperature stocks, flow, backup and all auxiliaries. Finite execution supports of 1e-40 C and kWh describe arithmetic residuals, not physical accuracy or a relaxation of the real-valued kernel problem.

[EnergyPlus's primary integration reference](https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/basis-for-the-zone-and-air-system-integration.html) describes zone heat storage and analytical balance solution; it also makes effective thermal mass dependent on physical assumptions. [BOPTEST's primary KPI definitions](https://ibpsa.github.io/project1-boptest/docs-design/core_kpi.html) distinguish full-system energy, integrated comfort deviation and 15-minute demand. These guide boundaries only. No EnergyPlus/BOPTEST execution, floor-area normalization, physical comfort qualification, plant commissioning or observed performance is claimed.
