# Maximum robust radius and fewest added radiant reads

The [first uncertainty study](../nist-room-radiant-robustness-v1/README.md)
excluded every 19 h schedule at 6 µK and reached its 65,536-node budget
at 3 µK. This successor keeps its calendar, perturbations, spacing,
baseline reads and four forecast-error limits. It aims to attain the
radius immediately below the inherited exclusion, then minimize the
number of additional reads at that radius.

The original branch search first tries the integer predecessor of
the excluded radius. When it finds a witness, a second search adds a
constraint on the number of reads. An added request reduces the
remaining count allowance by one. The extra negative-count coordinate
and its nonnegative support weights are handled by the original
tail-constrained tables. A feasible search at a tighter cap updates the
best witness. A complete exclusion at one below the attained count
proves the minimum. A node or trial limit preserves an open bound.

The audit independently recomputes the two endpoint predictions for
every scored issue. It checks each candidate schedule and both the
inherited radius exclusion and any new count exclusion on exact
integer budgets. The measurement analysis uses independent
post-screening integer offsets, the unchanged nominal hourly
comparison and realized forecast errors from one archived calendar.
Instrument accuracy and prospective acquisition remain open.
[NIST data](https://pages.nist.gov/netzero/data.html)

## Deviation from the first study

The change raises the per-trial ceiling to one million nodes and adds
a lexicographic count objective. The uninterrupted first capture and
its unresolved result remain part of the lineage. Method design used
this same archive. Before sealing, the inherited search found witnesses
at radii 5, 3 and 1 µK in 32,188, 179,806 and 56,207 nodes respectively.
At 5 µK the candidate count weights gave a witness at cap 138 and
exclusions at caps 137 and 136. These probes informed the registered
method. The capture and audit reproduce the selected certificates
on the same data.
