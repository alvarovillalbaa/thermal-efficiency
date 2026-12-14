# Joint comfort limits under parameter drift and net-heat error

All **301 previously comfortable boxes** admit an arbitrary net-heat
disturbance of **±1 W** while the thermal parameters vary within their
registered classes. The largest budget common to the 301 boxes lies
in **[1.04589, 1.05410] W**, rounded outward. Among the 64 boxes that
allow both capacitance and conductance to vary, their common limit
lies in **[6.90314, 7.24939] W**. The same source heat tape, fixed
weather phase per realization and initial interval apply throughout.
[Derivation](../../../../successors/joint-thermal-disturbance-v1/README.md) ·
[Refined boundary](../../../../successors/joint-thermal-boundary-v1/results/refinement.json)

| Net-heat budget | Certified boxes | Refuted boxes among the 301 |
| ---: | ---: | ---: |
| ±1 W | 301 | 0 |
| ±10 W | 298 | 3 |
| ±40 W | 249 | 52 |
| ±100 W | 0 | 301 |

The other 5,531 source boxes retain their original legal-member
violations at zero disturbance. They have no nonnegative robust
radius. For each admitted box, the exact reduction checks cooling
at maximum conductance and heating at minimum conductance, both
at the lowest allowed capacity. Every upper support comes from
the heating side, and in 292 boxes the two certified directional
intervals are disjoint, proving that overheating is the limiting
constraint. The 57 finite upper supports and 244 periodic upper
supports each certify a failure for any budget strictly above
their respective bounds. [Complete matrix](../../../../successors/joint-thermal-disturbance-v1/results/study.json)

The first frozen comparison encloses every admitted radius to
within 0.5 W. It leaves one decision open at 1 W because the
weakest box straddles that budget. A separately frozen, targeted
refinement narrows its interval to less than 0.01 W and certifies
1 W. Its upper support is on the first cycle at 9.65 h. The earlier
bound and its unresolved decision remain in the original record.
[Initial grouped bounds](joint-thermal-disturbance-analysis.json) ·
[Refinement protocol](../../../../successors/joint-thermal-boundary-v1/protocol.json)

Exact period reduction removes redundant time cells in 468 of the
514 directional jobs. The independent arithmetic checks all 37,507
main cover leaves and 776 leaves in the refinement. Both numerical
stages reproduce exactly in Python 3.11 and 3.12. These bounds
concern the synthetic temperature response law. Measured parameter
histories, capacity-change energy balance and electrical savings
remain outside the result.
[Independent audit](../../../../successors/joint-thermal-disturbance-v1/results/audit.json) ·
[Verification](joint-thermal-disturbance-verification.json)
