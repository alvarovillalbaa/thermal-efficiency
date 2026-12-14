# Radiant-reading uncertainty at 19 h spacing

This study uses the archived Year 2 UTC alignment 0 from the
[19 h study](../nist-room-radiant-19h-v1/README.md). It keeps the driver
traces, missingness, screen decisions, targets, baseline requests and
nominal hourly comparison fixed. Each admitted radiant input at a scored,
requested issue can move independently by an integer number of µK in
each room. Readings enter the frozen one-hour model after quantization and
screening. This is a post-admission sensitivity analysis.

The one-hour prediction is affine in the admitted input before rounding
to integer µK. Rounding is monotone, so evaluating the two input
endpoints and taking the larger absolute error gives the exact worst
error. Independent offsets can attain these maxima simultaneously. The
two inherited limits per room therefore reduce to an integer sum of
absolute errors and a count strictly above the nominal p95 allowance.
Rows using the driver fallback keep their nominal errors.

The two archived schedules are scored at their largest passing integer
radius within 0–100,000 µK. A separate search can change which scored
issues get added reads, subject to 19 elapsed hours between additions.
It uses the inherited tail-constrained subset search and support weights.
It tests the upper endpoint first and bisects with one-µK resolution.
An unresolved node limit stops refinement and preserves the last
proved feasible and excluded endpoints. Each feasible result includes a
schedule, and each exclusion includes a complete branch certificate.

The independent audit reruns the original prediction at both endpoints
and checks each archived or newly selected witness directly. It checks
every exclusion using the reverse-time prefix proof. The model uses
realized archive errors. Sensor calibration, correlated physical error
sources, screen changes and prospective acquisition remain open.
[NIST data](https://pages.nist.gov/netzero/data.html)
