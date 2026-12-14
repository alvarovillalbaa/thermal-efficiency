# Radiant update cadence in the NIST room forecasts

For **one-hour forecasts**, only hourly radiant updates meet the
registered comparison margins across every tested schedule phase,
room and year. With an update every two hours and the frozen driver
proxy between updates, the worst penalty reaches **15.72 mK MAE**
and **48.96 mK p95** against hourly updates. Carrying the previous
radiant-air gap reaches **17.32 mK MAE** and **80.80 mK p95**.

For **six-hour forecasts**, updates every six hours with the driver
proxy between updates stay within both margins. The maximum penalties
are **3.84 mK MAE** and **13.61 mK p95**. The driver-only control,
which uses no radiant readings, also meets both margins in every
room-year. Its largest increases over hourly radiant are 3.01 mK MAE
and 1.53 mK p95. The study therefore establishes little additional
six-hour accuracy from periodic radiant reads under these margins.

## All-phase penalties

Each cell lists the largest increase in MAE and in absolute p95,
respectively, over the matched hourly control. The two maxima can
come from different rooms, years or phases. Values are in mK.
The registered limits are 10 mK for MAE and 20 mK for p95.

| Interval | 1 h, cached gap | 1 h, driver proxy | 6 h, cached gap | 6 h, driver proxy |
| ---: | ---: | ---: | ---: | ---: |
| 1 h | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 2 h | 17.32 / 80.80 | 15.72 / 48.96 | 15.73 / 36.80 | 1.89 / 5.74 |
| 3 h | 29.20 / 86.76 | 23.09 / 59.59 | 23.62 / 53.02 | 3.40 / 9.15 |
| 4 h | 36.65 / 97.86 | 24.49 / 77.78 | 31.39 / 70.31 | 6.02 / 13.69 |
| 6 h | 49.71 / 89.60 | 28.46 / 81.62 | 46.47 / 109.31 | 3.84 / 13.61 |

In the six-hour schedule, 16.62–16.72% of scored six-hour forecast
issues coincide with a scheduled read. For one-hour forecasts,
updates every two hours with the driver proxy still lower MAE
against the driver-only control in every phase and room-year.
Their larger errors relative to hourly radiant exceed the
registered comparison margins.

## Evidence and scope

Actual issue radiant coverage is complete in both rooms on this
air-and-driver-eligible cohort. The one-hour roster has 3,437 and
3,232 issues across the two years. The six-hour roster has 3,421
and 3,207. The study uses the archived issue clock and retains every
phase of each deterministic withholding schedule. The fitted
coefficients are unchanged and issue HVAC and weather are held
for the lead. [Parent driver study](nist-room-radiant-drivers-findings.md) ·
[NIST archive](https://pages.nist.gov/netzero/data.html)

The independent audit reconstructs the UTC calendars and verifies
every phase and policy from the source data. Python 3.11 reproduces
the Python 3.12 first result byte for byte with network and file
writes disabled. Real outages, device sampling cost, other houses
and closed-loop thermal or energy effects remain open.
[Protocol](../../../../successors/nist-room-radiant-cadence-v1/protocol.json) ·
[Machine results](../../../../successors/nist-room-radiant-cadence-v1/results/study.json) ·
[Verification](nist-room-radiant-cadence-verification.json)
