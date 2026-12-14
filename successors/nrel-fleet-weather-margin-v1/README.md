# Magnitude of simultaneous auxiliary-runtime reversals

The [fleet study](../nrel-fleet-weather-reversals-v1/README.md) counted
strict rank reversals. This successor finds the largest common reversal
margin for each attainable number of pairs. For each pair, the margin is
the baseline lower site's new lower runtime bound minus the baseline
higher site's new upper runtime bound. A positive margin guarantees that
the pair reverses throughout the published rounding intervals.

The [protocol](protocol.json) retains eleven all-electric sites, six
temperature-bin centres, three per-site transport budgets, and both
weather-balance conditions. The fleet average weights sites equally
and remains uniform across the six bins. One arm additionally fixes
each site's mean outdoor temperature at 20 °F.

For every candidate subset, the prior exact linear program maximizes
the weakest reversal margin. Its primal supplies an attaining fleet
mixture. The nonzero dual weights on comparisons identify a smaller
set that already imposes the same upper bound. Any set containing those
comparisons inherits the bound. A finite cover excludes improvements
at each requested cardinality. The independent audit reconstructs the
program from bin transfers, checks exact duality and verifies the
cover and the literal weather witnesses.

The field values are Table 12 auxiliary-runtime shares outside defrost.
The new mixtures are deterministic sensitivity cases. Equipment
efficiency and measured seasonal outcomes require separate evidence.

[Findings](../../docs/results/2026/12-04/nrel-fleet-weather-margin-findings.md) ·
[Verification](../../docs/results/2026/12-04/nrel-fleet-weather-margin-verification.json)
