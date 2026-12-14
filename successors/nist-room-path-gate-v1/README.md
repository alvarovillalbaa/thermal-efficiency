# Twelve-hour endpoint and path excursions

Compare two reasons to abstain on a twelve-hour forecast in the
[NIST house archive](https://pages.nist.gov/netzero/data.html).
An endpoint excursion crosses ±0.5 K at the final hourly average.
A path excursion crosses it at any of the twelve future hourly
averages. Both compare against the same available room reading,
including its modeled one-hour reporting delay.

Keep the days, screened measurements and frozen 12 h age-aware
predictions from the [day-band study](../nist-room-day-bands-v1/README.md).
The score is the absolute predicted change at 12 h. Apply the
[earlier strict daily rank rule](../nist-room-excursion-gate-v1/README.md)
to Year 1 using each truth definition separately. A calibration
day with any excursion contributes the smallest score among its
excursions across both rooms. For the 10% daily budget, the threshold
is the score at rank `floor((n+1)/10)`. Declare inside strictly
below it and apply both fixed thresholds in Year 2.

Source labels in the inherited forecast identify hourly records.
For issue time `i`, the room average used as the reference has CSV
label `i-2h`. The first future hourly average has CSV label `i`,
ending at `i+1h`. The final one has label `i+11h`, ending at
`i+12h`. Group results by the last hour's UTC finish date.

Use `python3 -B run_path.py replay --freeze-sha256 SHA --study-sha256 SHA`
with the pins in the verification receipt. Run `audit_path.py` with
the same two flags for the independent raw-hour and policy check.

Hourly means cannot resolve excursions inside an hour. The same test
house supplies both operating periods. Grouping by target day retains
the original denominator, and forecast windows and days overlap.
The empirical error rates do not establish a probability guarantee,
occupied comfort or equipment operating authority.
