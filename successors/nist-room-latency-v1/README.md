# Room forecasts under observation latency

Use the previously admitted living-room and bedroom paths in the NIST
Year 1 archive. The first three hourly HVAC rows examined in each year
were compatible with start-labelled minute averages. Adopt a conditional
start-label interpretation for this study. The interval labelled
`L` ends at `L+1 h`, which is its earliest assumed availability.
Whole-year aggregation and publication delay remain open.
[NIST archive](https://pages.nist.gov/netzero/data.html) ·
[Minute/hour comparison](../../docs/results/2026/11-21/nist-minute-parity-findings.md)

Issue at the end of the nominal latest interval. Predict the average
over the interval ending 1, 3, 6 or 12 hours after issue. A common
extra delay of 0, 1 or 2 hours makes an older room, weather and HVAC
interval the latest available aggregate. Also test timely weather and
equipment inputs when just the room aggregate has that delay. Every arm
for a room and horizon uses the same issue and target labels. Require
the path from two labels before the latest nominal observation through
the endpoint to stay inside the same train or test partition and pass
the inherited hourly source checks.

Compare the last available room value, the frozen direct HVAC model
for the nominal horizon applied to the stale inputs, and a direct fit
trained to predict the endpoint from inputs of the right ages. The
timely-driver fit uses the same stale room temperature with the latest
completed weather and HVAC inputs. The outdoor gradient uses the
temperature available to that arm. The models never receive later
records as inputs or update on evaluation labels. Complete future
source support determines inclusion and supplies the score.

The outdoor-gradient coefficient is confined to [0,1]. The intercept,
electrical power and supply-minus-return temperature coefficients are
free. Verify the exact least-squares gradient conditions independently
of the solver. Report pooled errors and paired daily MAE contrasts so
overlapping hourly forecasts remain distinguishable from UTC days.
All forecasts concern hourly averages of one dwelling under the
recorded control. Energy use, heat delivery and the effect of changed
controls require different measurements.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
