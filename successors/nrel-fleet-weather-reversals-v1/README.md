# Simultaneous NREL runtime-rank reversals with fleet-wide weather balance

The [paired-weather study](../nrel-paired-weather-mismatch-v1/README.md)
lets each pair choose its own two temperature mixtures while retaining
the uniform average for that pair. This successor assigns every site
one mixture that must serve all comparisons at once. The average of
the eleven site mixtures stays uniform. Each site has the same
transport allowance from the uniform reference. A second arm also
holds every site's mean temperature at 20 °F.

For six bins, five signed prefix deviations determine the nonuniform
mixture. The adjacent differences give the deviations of bin masses;
the weighted sum of absolute prefixes gives the transport cost. The
sum of prefixes across sites vanishes when the average mix is uniform.
In the fixed-mean arm the sum of each site's prefixes weighted by the
temperature gaps also vanishes. For a selected set of site comparisons,
other sites can all take the average of their individual mixes. This
preserves the pooled mixture, site mean bounds and transport constraints
by convexity.

The rounded runtime curves come from NREL Table 12. A reversal is
strict when the upper runtime share at the previously higher site is
less than the lower runtime share at the other site. Site-specific
linear extrema first exclude pairs that could never satisfy this
condition even without the pooled constraint. For a candidate subset,
an exact rational linear program minimizes the largest adverse contrast.
Its dual certifies the optimum. When that optimum is nonnegative, the
positive dual weights on comparisons identify a conflict that cannot
all reverse together. Every larger feasible subset must delete at
least one member of that conflict. The search processes subsets in
decreasing cardinality until an attaining mixture matches the remaining
upper limit. It retains the full search certificate.

The auditor checks each primal and dual inequality, ranks the
simultaneous witness directly using all 55 comparisons, and reconstructs
the combinatorial search. The result concerns sensitivity of published
auxiliary-runtime shares outside defrost. The sites' actual hourly
weather histories, electricity use, and equipment effects remain
separate questions.
