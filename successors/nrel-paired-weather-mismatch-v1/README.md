# Paired weather mismatch with a fixed pooled temperature mix

This study revisits 55 all-electric auxiliary-runtime comparisons across
six matched bins of [NREL Table 12](https://research-hub.nlr.gov/en/publications/field-validation-of-air-source-heat-pumps-for-cold-climates/).
Unlike a shared change in weather weights, the two weights move in opposite
directions while their pooled distribution stays uniform. In the second
arm each site also retains the uniform mean temperature of 20 °F.
The outcome is auxiliary heating time outside defrost.

Write each site's weights as the uniform weights plus or minus a deviation.
The deviation steps can range from −1 to 1 in units of one sixth of the
total heating time. Their cumulative sums start and end at zero. The
transport distance from either site back to uniform equals the sum of
absolute cumulative deviations times the adjacent temperature gaps. The
distance between the sites is twice as large. On a fixed sign pattern for
the cumulative deviations, the cost is linear. Every vertex of that
polytope is a lattice path. At a vertex, active unit-difference constraints
link each variable to a zero anchor through integer differences. Otherwise
the unanchored variables could move together.

For the equal-mean arm, a linear slice fixes the mean of each site.
Its vertices are original vertices on the slice or crossings between two
vertices of the same sign polytope. Taking all cross-slice chords includes
every needed crossing. Project each arm onto runtime contrast and cost.
The lower convex hull supplies an attaining tie and a supporting line.
The independent auditor checks the line on lattice paths. For the
equal-mean slice, it finds a supporting mean multiplier in each sign
polytope. The two display-rounding endpoints give the first possible tie
and the first tie robust to all admitted rounding.

The site weather distributions are sensitivity scenarios. The archived
runtime shares come from the published table. These tests use bin centres
and leave hourly electricity, real weather weights and equipment attribution
open.
