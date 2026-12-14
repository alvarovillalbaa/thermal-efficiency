# Persistent bias and per-reading error on the NIST radiant schedules

Keep the four frozen request schedules, 3,232 Year 2 issues at UTC
alignment 0, the same one-hour predictors and the same nominal hourly
reference as the [constant-bias study](../nist-room-radiant-bias-v1/README.md).
In each room add one common integer offset with magnitude at most B
and a separately chosen integer error with magnitude at most J to
each selected and admitted radiant reading. The two rooms may have
different offsets. Screening, quantization, driver fallbacks and
targets stay fixed. [NIST archive](https://pages.nist.gov/netzero/data.html)

At a fixed common offset the two endpoints of each independent error
interval suffice. Each admitted reading affects only its own
one-hour prediction, so selecting each worst endpoint separately
attains both the sum of absolute errors and the tail count.
Rounding to nearest with ties to even is monotone. For a range of
common offsets, each reading's worst absolute error is bounded by
the larger of its values at the two common-offset endpoints.
The unrounded worst absolute error is convex. The sum of its rounded
values throughout the range is bounded by the larger rounded endpoint
sum plus one microkelvin for each affected reading.

For each integer J from zero through one beyond the inherited
independent-error limit, report the largest centered integer B, or
infeasibility at B = 0. Keep contiguous passing intervals and a
first failing signed bias witness. A known failure at J = 0 bounds
all later searches because the independent error can be zero.
Monotonicity in J excludes every value past an infeasible B = 0.
Cross-check the two axes against their separately verified predecessors.

The audit reconstructs every passing interval and strict failure
using exact rational rounding. At registered jitter checkpoints it
also calls the literal frozen forecaster to verify the limiting points.
The result is a retrospective forecast-error sensitivity for four
already selected schedules. Instrument accuracy, scheduler
optimality, comfort control and building transfer remain open.
