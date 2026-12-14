# How much can the shared weather mix change an auxiliary-runtime ordering?

The [matched-weather study](../nrel-auxiliary-weather-v1/README.md)
compares heating-time fractions across six outdoor-temperature
bins using equal weights and arbitrary shared weights. This
successor measures the least perturbation of the equal-bin
mixture that can change each pair's ordering. Moving a fraction
`m` of heating-time weight from a bin centred at `a` to one
centred at `b` costs `m*abs(a-b)` in degrees Fahrenheit. This is
average absolute displacement of the bin centres.
[NREL field-data catalogue](https://heatpumpdata.energy.gov/data/studies/nrel-field-validation-air-source-heat-pumps-cold-climates-2021-2023)

Orient the matched contrast so that the published equal-bin
order is positive. Both display-rounding models admit the same
pair of extrema for every bin. The lower endpoint gives the
most favorable conditions for reversal. The upper endpoint
ensures that any reversal found at that shared mixture holds
throughout the rounding interval. For each endpoint vector,
the solver fills the steepest remaining segments of the
benefit-versus-cost envelopes until the mixture reaches zero.
It also records the source-to-destination moves and a supporting
multiplier of the contrast constraint.

The audit checks the original balance of weight at each origin
and verifies the lower certificate against every destination.
The two certificate values agree exactly at a tie. A strictly
negative bin supplies a strict reversal at costs arbitrarily
close above the tie radius. If the smallest bin effect is zero,
a tie may be attainable and a strict reversal is impossible.

These are paired comparisons of reported auxiliary runtime at
the observed temperatures. Causal equipment performance,
electrical energy, weather frequencies and whole-winter
representativeness require other evidence.
