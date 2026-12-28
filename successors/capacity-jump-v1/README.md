# A one-jump obstruction to thermal comfort

Keep the [parent model](../capacity-exchange-v1/README.md), including
the ±1 W net-heat error, capacity decrease bound, initial band and fixed
weather phase. Let c and M be the minimum and maximum capacity. Start at
c, use one legal constant conductance, and follow the chosen plant up to
a specified time. Then add capacity M−c and keep capacity at M forever.
The history satisfies the parent's monotone transformed-capacity condition.

Take the inlet temperature a distance δ from the pre-jump temperature,
toward the chosen comfort boundary. Sensible-energy conservation gives
the post-jump temperature change as δ(M−c)/M in that direction. A jump
violates comfort whenever this change exceeds the immediate pre-jump
reserve. The controlling sign of the independent heat error and endpoint
of the initial band are the same ones used in the directional reference.
[Unsteady control-volume balance](https://pressbooks.bccampus.ca/thermo1/chapter/5-2-steady-flow-and-transient-flow/)

At a finite support time, choose the fixed sinusoidal phase that aligns
its filtered temperature contribution with the adverse direction. Then
the stored interval for pre-jump reserve bounds the post-jump violation.
When the support is at zero, continuity of the pre-jump temperature
gives a sufficiently early strictly positive jump time for every
strict violation of the limiting reserve.
At a periodic support, a minimum-capacity run approaches the adverse
phase's periodic response. Any strict violation of the limiting jump
reserve therefore also occurs at finite time with a late jump. These
constructions give necessary upper bounds for all admitted histories.

For the role that was unresolved at 0.001 K, refine the limiting upper
temperature reserve's entire first-period cover and periodic limit. Its
lower bound still divides the two directional temperature reserves by the
parent's sharp uniform gain (M−c)/c. The sufficient and necessary bounds
may involve different trajectories. The protocol records the targeted
selection after exposure to the parent cohort. [Protocol](protocol.json)

Replay `run.py replay --freeze-sha256 HASH` with the pinned value from
the [verification receipt](../../docs/results/2026/11-25/capacity-jump-verification.json).
