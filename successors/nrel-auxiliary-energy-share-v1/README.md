# Auxiliary runtime and electricity in the NREL winter summary

This calculation stays within the 2021–2022 reporting window of
[Table 11](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=56). It uses the
verified [heating ledger transcription](../nrel-field-cop-boundary-v1/README.md),
the auxiliary-on percentage from the same table, the rated resistance
capacity from [Table 5](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=30),
and the post-defrost average from [Table 13](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=80).
Table 13 concerns the shaped recovery intervals reported by the authors.
It supplies a nominal-capacity consistency check. It does not supply a
seasonal reverse-cycle energy split. The dual-fuel site remains in the
roster with unmeasured gas energy and receives no electrical backup ranking.

Let `C` denote reported compressor-based heating electricity, `A` reported
auxiliary electricity during heating, and `D` total reverse-cycle electricity.
The heating-only comparison uses `A/(C+A)`. The expanded comparison uses
`(A+R)/(C+A+D)`, where `R` is the unidentified resistance electricity already
inside `D`. Both ratios describe the stated components. They omit separately
unresolved auxiliary-only blower allocation and other modes. They are
electrical shares, with no inference about net useful heat.

## Bounding the unidentified split

The energy-only analysis allows `0 <= R <= D`. Two conditional analyses
use the rated strip capacity `P` as a limit. Both add `R <= P H d` and
`A <= P H a` from monitoring hours `H`, defrost time fraction `d` and auxiliary
on fraction `a`. When the auxiliary on fraction is interpreted as including
reverse-cycle strip operation, also impose `A+R <= P H a`. Under the alternative
interpretation the two energy pools have separate runtime budgets. Neither
interpretation is imposed on the published data. The comparison with
post-defrost cycle power tests the stronger assumption that the nameplate
also bounds measured power in that separate mode.

Use the display intervals for energies, percentages, hours and post-defrost
power. For the upper share, the capacity constraints are weakest at the
largest admissible time and the denominator is smallest at the lowest `C`.
At that corner, `R` is the minimum of the applicable affine upper bounds.
The formula for share is linear-fractional on each piece. Evaluating the
vertices of those pieces gives sharp bounds in the stated envelope. The
independent audit enumerates vertices of the three-variable polytope in
`(A,D,R)` directly. Every pair comparison allows its two sites' inputs to
vary independently inside their boxes. Shared uncertainty and different
boundary interpretations are carried separately.

This calculation does not join the uncertain-winter Table 12 rows, claim a
calibrated power limit, or estimate seasonal post-defrost recovery energy.
The dataset catalogue lists hourly CSVs for the field sites. The transports
available for this study could not read them. Calibration, site-level
ledger recovery, and causal explanations therefore stay open.
