# The 55–60 °F bin can account for the Site 2 energy residual

The additional warm-temperature bin shown in Figure 38 can account
for the entire Site 2 heating-resistance discrepancy under the
published nominal **20 kW** capacity. At a two-pixel digitization
allowance, one feasible allocation puts **195.94 kWh** and
**22.81 hours** in the 55–60 °F bin, an average of **8.59 kW**.
That allocation also matches Table 11's rounded total energy and
auxiliary-on time. [Figure 38](https://docs.nlr.gov/docs/fy23osti/84745.pdf#page=67) ·
[Figure 41](https://docs.nlr.gov/docs/fy23osti/84745.pdf#page=72)

| Site 2 bar allowance | Energy assigned to 55–60 °F (kWh) | Warm hours | Minimum cap for energy alone (kW) | Fit with Table 11 hours at 20 kW |
|---:|---:|---:|---:|---|
| 1 pixel | 238.42–344.75 | 11.32–19.01 | 13.84 | Infeasible |
| 2 pixels | 195.94–379.83 | 7.55–22.81 | 9.03 | Feasible |
| 3 pixels | 153.46–414.92 | 3.77–26.62 | 8.14 | Feasible |

The energy and hour columns enclose the marginal quantities before
applying the cap. The minimum-cap column applies the same ceiling
to every visible heating bin and the extra warm bin. It matches
the reported total energy before imposing the separate runtime
constraint. The two-pixel example assigns 3,445.5 kWh over
395.16825 hours in total, both within the report's rounding bands.
[Table 11](https://docs.nlr.gov/docs/fy23osti/84745.pdf#page=56)

At one pixel the highest plotted runtime is **372.62 h**, below
Site 2's printed lower bound of **395.17 h**. Site 8, the companion
panel, has the same sensitivity: at one pixel its plotted upper
bound is **490.49 h**, below the printed **513.06 h**. Both sites'
energy and time totals can fit with two or three pixels. Site 8's
visible heating bars already allow all of its Table 11 energy,
leaving its omitted energy lower bound at zero.

The fit provides a conditional explanation for Site 2. It assumes
that the two figures and Table 11 share the heating-mode boundary
and that the missing energy belongs to 55–60 °F. The feasibility
test applies a power ceiling with no calibrated lower power per
bin. The visible data
leave the actual distribution across unplotted temperatures and
meter samples undetermined. Table 12 ends at 32 °F and its winter
label is ambiguous, so the warm-hours constraint comes from
Figure 38. [Methods and source bounds](../../../../successors/nrel-warm-bin-residual-v1/README.md)

The independent audit verified all 26 native bin spans, six
digitization sensitivities and the intersecting energy and time
allocations. The exact result reproduced byte for byte in the Gitless
offline stage. The EN-04 native verification separately reproduced
1,296 modeled cases and checked 31,104 modeled intervals.
[Exact outcome](../../../../successors/nrel-warm-bin-residual-v1/results/study.json) ·
[Verification](nrel-warm-bin-residual-verification.json)
