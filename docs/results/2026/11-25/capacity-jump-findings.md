# A single capacity addition resolves the 1 mK comfort case

With the original ±1 W net-heat error, the common tolerable inlet mismatch
across the 171 variable-capacity boxes lies in **0.162077–0.271982 mK**.
Both endpoints are rounded outwards. Role 2021 determines both. The
previous common interval was 0.135387–470.293013 mK. [Model and proof](../../../../successors/capacity-jump-v1/README.md)

Keep the capacity at 3.75 kWh/K through 9.65 h, with conductance 0.2 kW/K,
the upper endpoint of the initial band, +1 W of net-heat error and one
fixed adverse weather phase. At 9.65 h raise the capacity to 6.25 kWh/K
with material 1 mK warmer than the zone. The mixing step raises the zone
by 0.4 mK. The resulting upper comfort violation lies in
**0.291207–0.291210 mK**. This admissible jump resolves the only open
1 mK decision. Continuing at the larger capacity preserves the allowed
history. [Recorded witness](../../../../successors/capacity-jump-v1/results/study.json)

The separately bounded first-cycle and periodic reserve for this upper
direction reaches **0.108051–0.108793 mK**. Its enclosure width is below
1 µK. The sufficient threshold uses the uniform gain over all allowed
histories, while the upper threshold comes from the one-jump witness.

## Full cohort

| Inlet mismatch bound | Certified | Refuted | Unresolved |
| --- | ---: | ---: | ---: |
| 0.001 K | 170 | 1 | 0 |
| 0.010 K | 170 | 1 | 0 |
| 0.100 K | 162 | 6 | 3 |
| 0.500 K | 145 | 18 | 8 |
| 1.000 K | 137 | 34 | 0 |

The new upper bound is stricter for 158 of 171 variable-capacity boxes.
It resolves 35 previously open budget decisions across the table.
The 64 boxes with both parameters varying have a common interval of
0.55227818–0.58515651 K. All 64 pass at 0.5 K, and at 1 K one fails
and 63 pass. The full study retains 130 fixed-capacity certificates
and all 5,531 original zero-disturbance refutations.

## Verification and scope

Independent arithmetic checks all 1,101 refined continuous cells and
342 directed reserves. Of the jump supports, 219 use positive times
in the first period, 56 use the initial right limit and 67 use a periodic
limit. The initial-limit cases rely on strictly positive jump times
approaching zero. This case was added during development before freezing
the follow-up. [Frozen protocol](../../../../successors/capacity-jump-v1/protocol.json) ·
[Arithmetic audit](../../../../successors/capacity-jump-v1/results/audit.json) ·
[Owner verification](capacity-jump-verification.json)

The first workspace verification checked registry links before writing
the owner receipt referenced by the registry. The corrected sequence
writes that receipt before validating the links. [Readback of the failure](capacity-jump-verification-order-failure.json)

The study assumes instantaneous sensible mixing and the net-exchange
balance of the parent model. The remaining interval separates the best
verified universal certificate from a specific obstruction. Physical
inlet, material and plant calibration remain open.
