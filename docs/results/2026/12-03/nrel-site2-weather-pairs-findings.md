# Site 2 outage electricity at comparable daily temperatures

At a two-pixel raster allowance and a 6 °F caliper, the largest matching made of guaranteed-temperature pairs has 27 pairs under either winter cutoff. Every such matching uses **23.24–65.54 kWh more per outage day** in the sum of outdoor-unit and auxiliary electricity. If every temperature-compatible edge is eligible, the contrast at the same 27-pair count spans **−11.65 to +102.33 kWh per pair** under the written cutoff and **−12.85 to +102.33** under the hours sensitivity. With that broader edge set and the same two-pixel allowance, strict positivity requires at least **39 of 42 pairs** or **41 of 43 pairs**, respectively. [Published Figure 37](https://www.osti.gov/servlets/purl/1973090#page=67)

The before window has 138 dates. The strict outage window contributes 42 dates when March 31 is omitted and 43 when March 31 is included. Each blue daily-temperature interval came from the published 0–70 °F scale. The seven horizontal rules agree with linear registration within 5/7 pixel. Blue pixels appeared on all 213 dates at each allowance. The analysis retains the preceding study's outdoor-unit and auxiliary bounds, including its full-axis rule for missing trace color. Each day appears at most once in a matching. [Prior energy extraction](nrel-site2-outage-energy-findings.md)

| Caliper | Max guaranteed pairs | Max possible pairs | Guaranteed edges at the guaranteed count, kWh/pair | Possible edges at the guaranteed count, kWh/pair | First positive count on possible edges |
|---:|---:|---:|---:|---:|---:|
| 2 °F | 0 | 42 | undefined | undefined | 33 |
| 4 °F | 7 | 42 | +20.61 to +56.27 | −30.47 to +133.56 | 36 |
| 6 °F | 27 | 42 | +23.24 to +65.54 | −11.65 to +102.33 | 39 |
| 8 °F | 37 | 42 | +23.04 to +69.15 | −4.13 to +87.89 | 41 |

The table uses the written winter cutoff and the two-pixel allowance. All 20 cases with a nonzero guaranteed count have a positive minimum on guaranteed edges. At those same counts the broader possible-edge bounds span zero in 18 cases. The two positive cases use a one-pixel allowance and an 8 °F caliper. At three pixels, both cutoffs lose strict positivity even at the maximum possible count for 6 and 8 °F. The lowest feasible full-count contrast is −1.98 and −2.61 kWh per pair, respectively, under the written cutoff. The frozen result retains these cases as well as the four cases with zero guaranteed pairs. [Exact result](../../../../successors/nrel-site2-weather-pairs-v1/results/study.json)

The contrast measures electricity in two plotted terms. Daily mean outdoor temperature leaves within-day conditions, indoor temperature, setpoints, blower use, load, delivered heat and causal attribution unresolved. The DOE catalog lists an hourly Site 2 CSV. The table-download route failed in this session and the local header request could not resolve the host. The analysis uses the published figure. [DOE Site 02 catalog](https://heatpumpdata.energy.gov/data/sites/nrel-2021-2023-cchp-site-02)

The independent audit reconstructs 639 temperature intervals and all 24 cases, verifies maximum matching cuts, checks residual costs for the reported optima and tests each positive threshold against the immediately preceding count. Python 3.11 reproduces the captured bytes and Python 3.12 audits them in a Gitless export with network-denial probes. Two wrong pins and one rehashed but incorrect matching certificate are rejected. [Protocol](../../../../successors/nrel-site2-weather-pairs-v1/README.md) · [Verification](nrel-site2-weather-pairs-verification.json)
