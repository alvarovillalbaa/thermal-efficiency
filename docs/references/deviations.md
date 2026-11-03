# Protocol deviations

Last updated: 2026-11-04

The 24-row pilot v1 was frozen at commit `ead6dbe` and completed with 24 feasible
rows and no errors. Before main outcomes, source v0.1.1 added explicit units,
the correct FND evidence-class spelling and a recorded predictive-planning
fallback. Pilot numerical outcomes are preserved. The latter change makes an
infeasible forecast's rule fallback visible instead of merely documenting that
behavior. Main uses a new source freeze. Pilot replay uses its original source
archive, not changed code. These are development corrections before confirmation;
no main outcome was available for choosing them.

The main design is a deliberately constructed synthetic factorial sensitivity
study. Its bootstrap bands describe reweighting of whole designed day blocks;
they are not confidence intervals for a climate/building/process population.
The sample count is coverage of three regimes and three joint parameter corners,
not a power calculation for measured research. Empirical G5 validation remains
conditional on acquiring equipment and building observations.
