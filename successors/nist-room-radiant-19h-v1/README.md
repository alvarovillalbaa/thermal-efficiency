# Joint feasibility of the 19 h radiant-read spacing

The [tail-constrained study](../nist-room-radiant-tail-spacing-v1/README.md)
found a feasible 18 h schedule. Its scalar bounds leave 19 h open in
Year 2, UTC alignment 0. This successor keeps the same forecast errors,
original requests and four limits and tests the remaining candidate.

A branch chooses whether to add the next remaining request. Taking it
skips all subsequent issues within 19 elapsed hours. A suffix table
gives the exact maximum weighted gain that can still be attained for
each living-room tail count. Use the remaining tail requirement and
nonnegative weighted targets to prune a branch only when every
continuation falls short on at least one certificate. The six tightest
weights come from the frozen conditional search. The individual
remaining cost axes also participate.

A feasible leaf gives a single schedule meeting all limits. A complete
preorder exclusion tree contains a branch marker for both choices or a
verified bound for each pruned leaf. Node exhaustion preserves the
open result. The audit checks the actual archived errors for a feasible
schedule or verifies each excluded subtree independently.

The search uses realized forecast errors from the NIST house.
[NIST data](https://pages.nist.gov/netzero/data.html)
