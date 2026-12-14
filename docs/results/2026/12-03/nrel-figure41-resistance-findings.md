# Figure 41 bounds resistance electricity during defrost

The published plot raises the number of strict reversals between
auxiliary-on time and the resistance share of reported electricity
from **three to seven**, conditional on the plotted defrost resistance
being part of the Table 11 reverse-cycle category. All seven hold
at the largest tested digitization allowance, three pixels per
component. The additions beyond the earlier Site 4 textual check are
Sites **5 and 7** and Sites **5 and 11**.
[Figure 41](https://docs.nlr.gov/docs/fy23osti/84745.pdf#page=72) ·
[Table 11](https://docs.nlr.gov/docs/fy23osti/84745.pdf#page=56)

| Bar-height allowance per component | Strict electricity-share orders | Strict reversals from auxiliary-on time |
|---:|---:|---:|
| 1 pixel | 54 of 55 | 7 |
| 2 pixels | 52 of 55 | 7 |
| 3 pixels | 51 of 55 | 7 |

The seven reversed pairs are 1–4, 4–10, 5–7, 5–11, 6–10, 7–11, and
11–12. For example, with the two-pixel allowance, Site 5's resistance
share is **35.15–38.30%** and Site 7's is **25.82–34.12%**. The report
rounds their auxiliary-on times to 6.0% and 8.3%, respectively.
The numerical comparison uses the full Table 11 print-rounding intervals.

The figure-only split assigns **51.44–71.07%** of Site 4's visible
resistance energy to defrost at the two-pixel allowance. The claim that
this fraction exceeds half is sensitive to the raster allowance.
For Site 7 the plotted fraction is **70.88–81.10%** even at three pixels.
These fractions describe the plotted resistance categories.

## Coverage check

Site 2's plotted heating-mode resistance subtotal stays at least
**153.46 kWh below** the smallest Table 11 heating resistance value
even at the three-pixel allowance. The other ten sites overlap Table 11
at two and three pixels. The plot displays the −5 to 55 °F interval.
The gap can reflect figure coverage or aggregation and remains recorded
as a source discrepancy. The Table 11 share uses the orange bars
as a lower bound and allows additional reverse-cycle resistance
electricity up to the reported total. The latter accounts for the
reverse cycle and excludes separate recovery.
[Field report, heating-season summary and defrost sections](https://doi.org/10.2172/1973090)

The audit reconstructed 132 bin readings from eleven native embedded
panels, checked 33 exact allocation intervals and recomputed all
55 pair outcomes. Replay matched byte for byte in the Gitless offline
stage. The native simulator verifier separately reconciled 31,104
intervals across 1,296 modeled cases. The hourly CSV requests returned
HTTP 400 or a download error, leaving meter-level attribution and
delivered heat during defrost open.
[Method](../../../../successors/nrel-figure41-resistance-v1/README.md) ·
[Exact outcome](../../../../successors/nrel-figure41-resistance-v1/results/study.json) ·
[Verification](nrel-figure41-resistance-verification.json)
