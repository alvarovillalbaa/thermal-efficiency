# Sensible heat carried by changing capacity

The earlier one-zone model lets the effective heat capacity C
change over time. Here its net positive variation enters as
well-mixed material with a bounded sensible temperature
offset. Net negative variation leaves at the zone temperature.
The reference temperature Tref is arbitrary and fixed. The
stored sensible energy is E = C(T−Tref). Beside the original
heater, exterior exchange and signed heat disturbance, the
energy balance has the terms

    (Tin−Tref) dC+ − (T−Tref) dC− .

The positive and negative parts come from the net capacity
history, with no independent simultaneous throughflow. At an
upward jump, the added capacity arrives at Tin and the new
temperature is the capacity-weighted mixture. At continuous
outflow the term cancels the stored-energy derivative due to
removal, leaving the original temperature response. If the
inlet matches the zone, capacity changes recover that response
at jumps as well.
[Unsteady control-volume balance](https://www.hsmuniversity.org/ca/course/pet-230-engineering-thermodynamics/lesson-9-unsteady-flow-processes-filling-and-emptying) ·
[Parent comfort analysis](../joint-thermal-disturbance-v1/README.md)

## Sharp temperature amplification

Write c and M for the minimum and maximum capacity, h for the
minimum conductance, k = h/c, and X = (M−c)/c. A unit bound
on the inlet mismatch relative to pre-exchange temperature
adds at most Γ(t) K to the load-free difference equation
between the two zone responses. The positive envelope Γ
has zero initial value, continuous evolution
`dΓ = −(H/C) Γ dt + dC+/C`, and upward jumps of
`ΔC/Cafter`.

The retained capacitance class has
`dC− ≤ k(C−c)dt`. A barrier is

    B(C) = X − log(M/C).

It lies between (C−c)/c and X, so it starts above zero.
During decreases, the loss of barrier height is at most
`h(C−c)/(c C) dt`, no larger than the decay of Γ at
the barrier. During continuous increases the barrier
has the same positive increment as Γ, with additional
decay in Γ. At jumps, the log increment is at least
ΔC/Cafter. The comparison also covers positive singular
continuous variation using the same Stieltjes chain rule.
Thus the maximum deviation from the old response is no
larger than X times the inlet mismatch.

For sharpness, hold H=h, let C fall according to
`C=c+(M−c)exp(−k t)` for duration τ and reset instantly to M.
The drain's attenuation is `M/(c exp(kτ)+M−c)`.
Under repeated cycles the post-reset gain tends to
`X C(τ)/M`. As τ tends to zero this tends to X, so every
smaller uniform amplification constant fails for some allowed
path. A finite cycle envelope independently checks this formula.

## Comfort brackets with ±1 W of net heat error

The certified endpoint divides the smallest absolute
temperature reserve of the two accepted critical plants by
X. The reserves include both the first cycle and the periodic
limit and both signs of the 1 W heat error. Numerical cells
can also use the accepted directional heat radius D0 to
lower-bound the reserve at t by
`(D0−D)(1−exp(−tH/c))/H`, where D=1 W.

For an obstruction, allow rapid drain/reset cycling near M
while keeping H at either legal endpoint. The baseline
response converges uniformly to the constant-M response
as τ tends to zero, by the exponentially stable difference
equation. The post-reset input gain tends to Xh/H, since
the incremental drift is k(M−c)/M and the decay rate is H/M.
Choose the capacity cycle phase so post-reset times approach a
periodic extreme. Use one allowed fixed weather phase for that
extreme. A strict violation of the shifted periodic limit
implies a finite violation for sufficiently small positive
τ and sufficiently many cycles. Each obstruction threshold
is therefore the directed periodic room divided by Xh/H.
The sufficient and necessary bounds do not claim equality.

Capacity-fixed roles have no exchange under this contract.
Earlier legal-member refutations remain valid. The same
source commands, initial states and weather tapes are retained.
Field measurements, physical throughput and equipment
qualification remain open.
[Frozen scope](protocol.json)

Replay `run.py replay --freeze-sha256 HASH` using the
[verification receipt](../../docs/results/2026/11-25/capacity-exchange-verification.json).
