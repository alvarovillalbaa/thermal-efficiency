# Site 2's winter resistance use during the reported compressor outage

At least **67.9%** of Site 2's winter auxiliary electricity in Figure 37
falls inside the dates NREL associates with compressor nonoperation
across the registered raster allowances and date choices. At the reference
allowance and the written March 30 cutoff, the plotted share is **71.6–95.7%**
and the 43 overlapping days account for **2.323–3.596 MWh**. Both parts
of each share come from Figure 37's red daily electricity trace.
[Study and method](../../../../successors/nrel-site2-outage-energy-v1/README.md)
· [NREL report, Figure 37](https://www.osti.gov/servlets/purl/1973090#page=67)

| Calendar allowance | Through Mar 30, from Feb 16 | Through Mar 30, from Feb 17 | Through Mar 31, from Feb 16 | Through Mar 31, from Feb 17 |
|---:|---:|---:|---:|---:|
| ±1 pixel | 73.7–94.8% | 73.1–94.6% | 73.9–94.8% | 73.3–94.7% |
| ±2 pixels | 71.6–95.7% | 70.6–95.6% | 71.8–95.8% | 70.8–95.7% |
| ±3 pixels | 69.2–96.5% | 67.9–96.4% | 69.4–96.5% | 68.0–96.4% |

The authors give February 16 through April 11 as the outage window. The
February 17 starts omit the onset day. Both winter summaries end before
April 11. Section 5.1 gives March 30 as the winter cutoff, while Site 2's
4,367 reported hours motivate including March 31 in a second calculation.
Every red-trace sum intersects Table 11's 3,445.5–3,446.5 kWh rounding
interval. For March 30 at ±2 pixels the raster sum spans 2.487–4.515 MWh.
That overlap leaves the exact cutoff and the reconciliation of the daily
series with the table's heating-only boundary unresolved.
[NREL report, §5.1, §5.4 and Table 11](https://www.osti.gov/servlets/purl/1973090)

The orange outdoor-unit series averages at least **18.7 kWh/day** before
February 16 and at most **2.24 kWh/day** over February 17–April 10 with
the widest allowance. The report's diagnosis and the digitization both
use Figure 37. The raster establishes a timing and energy contrast for
this case. Compressor-state telemetry, mode-labeled electricity and
delivered-heat records would be needed to distinguish the operating
mechanism, reconcile Table 11, or estimate a counterfactual at equal service.

The exact native raster, frozen protocol, first-attempt record and daily
intervals are retained. The eight labeled month ticks fit the registered
calendar scale within 0.435 pixels. Python 3.11 reproduced the captured
result byte for byte. A separate row scan in Python 3.12 verified the
1,278 daily trace intervals, 54 energy accounts and 12 winter shares.
Both ran in a network-denied Gitless export. Incorrect input pins were
rejected.
[Exact results](../../../../successors/nrel-site2-outage-energy-v1/results/study.json)
· [Verification](nrel-site2-outage-energy-verification.json)
