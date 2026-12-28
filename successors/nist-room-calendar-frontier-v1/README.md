# Threshold choices and the daily false-inside budget in the NIST house

Keep the three [frozen twelve-hour scores](../nist-room-peak-forecast-v1/README.md),
the measurement clocks, complete target-day cohorts and 0.5 K path
criterion. Compare one global score threshold with thresholds by UTC
target month and by target month and room. The room and target month
are known at issue time. Use the same Year 1 calibration dates and the
same matched Year 2 dates. [NIST test-house data](https://pages.nist.gov/netzero/data.html)

The objective is the number of correctly declared inside room-hours.
A day costs one unit if either room has at least one false inside
declaration. Optimize the Year 1 empirical frontier at every integer
day budget. Select the policy at the previous strict calibration's
13-day allowance and carry the exact thresholds into Year 2.
As a ranking diagnostic, separately compute the Year 2 frontier
using its realized labels. Those thresholds do not enter transfer.

For a group of room-hours, enumerate all attainable prefixes of
its score order. Keep tied scores together. A threshold accepts
scores less than or equal to its largest admitted calibration score.
The empty prefix abstains. Each prefix carries the set of dates
on which it makes a false declaration. Among prefixes having the
same set, retain the largest correct count, then the smallest
false count and the lowest cutoff. Replacing one prefix by this
representative cannot change any downstream false-day unions.

Combine the two room sets by union within each month. Across
calendar months the day sets are disjoint, so their cardinalities
add. Integer dynamic programming chooses the most correct inside
declarations at each total false-day allowance, then prefers fewer
false declarations, fewer affected days and lexicographically
lower cutoffs. The audit independently constructs per-room states
from the first false score on each day and recomputes each budget
frontier through a separate recursion.

Earlier forecast scores and Year 2 outcomes were inspected in
prior studies. Both years are operating periods of one house.
The diagnostic frontier measures retrospective score discrimination.
Transfer counts are descriptive and leave prospective calibration,
subhourly excursions, occupant comfort and controller operation open.
