# Forecasting the largest room temperature excursion over twelve hours

Use the same issue times, complete UTC target days, 12-hour path
labels and assumed one-hour extra reporting delay as the
[path-gate study](../nist-room-path-gate-v1/README.md). The change is
measured from the last available room average. Compare the absolute
12-hour forecast change, the maximum of the absolute forecasts for
1, 3, 6 and 12 hours at that same issue, and an affine forecast trained
to predict the largest observed absolute change over all twelve hours.
[NIST data](https://pages.nist.gov/netzero/data.html)

The third forecast uses the same three origin covariates as the
other two. Exact least squares fits the peak target on the inherited
Year 1 training split. Only prediction scoring clips negative outputs.
The other scores reuse the frozen signed-change coefficients. Drivers
come from the same stale source row for all models. Fit weights are
equal per training window within each room.

On the earlier study's February–June Year 1 calibration days, set the
threshold separately for each score at the original strict daily rank.
Apply the three fixed thresholds to the matched and full Year 2 periods.
For each keep both the number of declarations and the number of days
with a false inside declaration. The retrospective comparison concerns
hourly averages in a single test house. It does not see subhourly
extrema or quantify a prospective frequency guarantee.

Run `python3.12 -B run_peak.py seal` and `capture --freeze-sha256 PIN`
once. Reproduce with `replay --freeze-sha256 PIN --study-sha256 HASH`.
Run `audit_peak.py` with both pins to check literal UTC paths, affine
training optimality and the strict decision totals.
