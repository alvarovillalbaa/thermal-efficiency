# Simultaneous changes in NREL auxiliary-runtime rankings

The [shared-weather radius study](../nrel-auxiliary-weather-radius-v1/README.md)
finds the least perturbation that can reverse each comparison separately.
Here one mixture must work for all selected pairs at once. The mixture
applies to all eleven sites and stays within the stated transport budget
of the uniform six-bin reference. Use the high endpoint of the reported
runtime share at the site originally ranked higher and the low endpoint
at the other site. Their difference vector is the largest contrast
allowed by the two audited display models.

For a subset of pairs, minimize the largest adverse contrast. A negative
optimum certifies a simultaneous strict reversal of the entire subset.
Write each bin mass as `1/6 + v_i - v_(i-1)`, where the two boundary
prefix deviations are zero. The transport cost is the sum of absolute
prefix deviations times the adjacent temperature gaps. Splitting each
prefix deviation into two nonnegative variables makes the budget linear.
An auxiliary variable moves all subset contrasts by the same margin.
Shifting that margin by a constant gives a feasible start at the
uniform mixture. The exact simplex calculation uses a deterministic
variable ordering for tied pivots.

The audit checks certificates without using the simplex. Each inequality
for an included contrast has a nonnegative weight, and those weights
sum to one. The maximum contrast is at least their weighted average.
Let `D_j` be the resulting averaged contrast at bin `j`. For any
nonnegative transport price `p`, the expression
`mean_i min_j(D_j + p*|T_i-T_j|) - p*budget`
is a lower bound for the maximum contrast over every feasible mixture.
This follows by applying each source-bin minimum to every feasible
transport out of that bin. When the bound matches a feasible primal
mixture, the subset optimum is exact.

Pairs ruled out by the individually audited radii cannot enter any
simultaneous strict reversal. Every nonempty subset of the remaining
pairs gets a certificate. A feasible count can therefore be compared
against all larger counts, and the same weather weights support every
reversal in the reported witness. This is a joint sensitivity of
reported auxiliary runtime across bin centres.
