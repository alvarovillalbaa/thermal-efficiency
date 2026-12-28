# Constant radiant sensor bias on the NIST Year 2 schedules

The [independent-error study](../nist-room-radiant-radius-v1/README.md)
found a five-microkelvin optimum at 19 hours between added reads.
Here one integer bias is shared by every admitted radiant reading
from the same room. The two rooms may have different biases.
This gives a sensitivity to a persistent calibration shift on four
unchanged schedules. [NIST archive](https://pages.nist.gov/netzero/data.html)

Keep the original 18 h and 19 h schedules and the 139- and 138-read
19 h witnesses at radius 5 µK. Keep screening and missingness,
driver-only fallbacks, forecast coefficients, targets, and the
nominal hourly comparator fixed. Bias is added after screening and
input quantization. In each room and each sign, find the first
integer bias failing either the absolute-error sum or the count
strictly above the p95 limit. Search up to 100,000 µK per sign.

A pointwise prediction is rounded from an affine function, so the
absolute error on an interval is bounded by the greater endpoint
magnitude. This gives an upper bound on the error sum and tail count
even when different rows peak at different endpoints. A second bound
on the sum uses convexity before rounding. The unrounded affine
absolute-error sum peaks at an endpoint. Each affected row contributes
at most 0.5 µK of rounding error there and another 0.5 µK at an
interior probe. The sum of rounded errors is thus at most the larger
rounded endpoint sum plus the number of affected rows.

Split an integer interval only if neither bound can certify its sum
or if its tail bound exceeds the limit. Search smaller magnitudes
first. A passing interval certificate and the first failing point
prove the largest centered bias radius. The independent audit calls
the frozen forecast directly at certified endpoints and failing
points. The experiment retains hindsight schedules and compares
calibration-shift assumptions. Instrument uncertainty and prospective
operation remain open.
