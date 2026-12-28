# Can the 55–60 °F bin account for the Site 2 energy residual?

Figure 41 shows heating-mode resistance electricity from −5 to 55 °F.
Figure 38 shows auxiliary-only and compressor-plus-auxiliary hours
through 60 °F for Sites 2 and 8. This study tests a specific coverage
hypothesis: all heating resistance electricity outside Figure 41 belongs
to the additional 55–60 °F bin. The test matches the published
winter and operating-mode boundary conditionally. [Report, Figures 38 and 41](https://doi.org/10.2172/1973090)

The two embedded RGB images on PDF page 67, printed page 52, were
extracted with `pdfimages -f 67 -l 67 84745.pdf panel`.
The visible red and orange mode segments are adjacent. Their
combined span gives one auxiliary runtime interval per temperature
bin. Allow one, two or three pixels of height error per bin and one
pixel in the vertical calibration span. Use the same height allowances
in the [frozen Figure 41 electricity bands](../nrel-figure41-resistance-v1/README.md).

For each visible bin with energy `E_i` and auxiliary time `t_i`, a
power cap `P` imposes `E_i ≤ P*t_i`. The unplotted bin has the same
cap but no independent energy measurement. At a given cap, matching
Table 11 is possible if its energy interval intersects the total
interval attainable across the bins. The lower bound on the sufficient
cap comes from the bin lower bounds and the piecewise-linear sum of
the attainable upper energies. The study also tests the cap from
Table 5 with the extra condition that the displayed hours must match
Table 11's rounded auxiliary-on fraction. A feasible case retains its
actual bin allocation.

The tests are accounting feasibility checks using published summaries.
A conditional fit does not identify which out-of-window samples
occurred. Omitted bins, Table 11's auxiliary-on classification,
and measured power can each change the comparison. The Table 12
summary ends at 32 °F and has its own winter-label ambiguity. The
test here uses Figure 38 for the warm runtime instead.
