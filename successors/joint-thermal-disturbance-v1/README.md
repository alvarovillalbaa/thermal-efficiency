# Joint robustness to thermal parameter variation and net heat

This successor combines the earlier parameter-variation class with any
measurable net-heat error d(t) satisfying |d(t)| ≤ D. It keeps the same
cold-outdoor model, source commands, fixed phase and initial interval.
The added heat term need not repeat. [Parameter class](../varying-parameters-v1/reference.md) ·
[Previous fixed-plant heat bound](../heat-disturbance-v1/reference.md)

## Exact two-sided comparison

Let c be the lowest allowed capacitance. Compute a lower reference with
constant (c, Hmax) and d = −D, and an upper reference with (c, Hmin)
and d = +D. The lower reference only needs to stay above the lower
comfort boundary. The upper reference only needs to stay below the
upper comfort boundary. These two conditions are necessary because
both references belong to the allowed class.

For the actual admissible C(t), the earlier positive capacity map
keeps each of these one-sided bounds at the corresponding fixed H
and signed input. Denote the resulting barriers by Tlow and Thigh.
For the lower comparison the difference T − Tlow obeys

    C (T − Tlow)′ = −H(T − Tlow) + (H − Hmax)(Tout − Tlow) + d + D.

The source terms on the right are nonnegative, since Tlow is at
least the outdoor temperature. This places every admissible
trajectory above Tlow, including Thigh. The upper comparison now
uses Tout ≤ Thigh and makes both corresponding source terms
nonpositive. Thus T ≤ Thigh. The two reference checks are sufficient
for the full class, including simultaneous variations.
[Monotone input comparison context](https://doi.org/10.1109/TAC.2003.817920)

Each directional reference disturbance is constant. For a period of
the forcing, the state each cycle is a convex combination of the
first-cycle and periodic responses at the same offset. This makes
first-cycle and periodic tests sufficient and necessary for closed
comfort. If the registered 48 h tape contains an integer number of
complete heater cycles, the evaluation can use one heater cycle for
constant outdoor temperature or the least common heater and weather
period when weather varies. A tape with a truncated final cycle
retains its full 48 h period.

## Certified numeric radius

For either side let m(t) denote the directed nominal centre margin
from its comfort boundary, and write e(t) = exp(−tH/c).
The normalized non-weather margin at positive t is

    B(t) = (m(t) − initial_half_width · e(t))/(1 − e(t)).

On each held heater segment the centre is affine in e(t), so B is
a linear fractional function of e(t) and is monotone on the
segment. Its minimum on a closed cell is therefore at an endpoint.
At t = 0 the strictly interior initial interval makes the one-sided
limit of B positive infinite. The actual t = 0 constraint holds
independently.

Divide the weather response radius by 1 − e(t) as well. The result
is bounded by the outdoor amplitude A, since the normalized
convolution is a positive average of the weather input. Over a
positive-time cell it is also bounded using the usual first-cycle
phasor formula and monotone factor e/(1 − e)². Subtract the smaller
weather bound from the non-weather endpoint minimum, then multiply
by H to obtain a conservative leaf radius. Point evaluations or
periodic extrema supply upper supports. A budget strictly above
an upper support violates the original closed band under a
constant signed disturbance and a fixed phase. When the support
is periodic, convergence to the strict limit yields a finite
violation.

The true radius is the smaller of the two directional radii.
An earlier legal constant-member violation at D = 0 refutes the
entire nonnegative budget class for that box. The independent
calculation rebuilds every carried time leaf with alternating
exponentials and half-angle weather enclosures. It also rebuilds
the periodic centres directly from their fixed states.

All radii concern the stated synthetic one-zone response. An
energy balance for physical capacity variation, equipment
calibration and electrical savings remain outside this result.

Replay `run.py replay --freeze-sha256 HASH` with the external
freeze digest in the
[verification receipt](../../docs/results/2026/11-25/joint-thermal-disturbance-verification.json).
