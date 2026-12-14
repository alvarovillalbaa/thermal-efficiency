# Lower peak forecast error leaves fewer usable twelve-hour declarations

On **132 matched Year 2 days** in the NIST test house, fitting
the largest hourly room temperature change lowers mean absolute
peak error from **0.454 K to 0.300 K**. With the same Year 1 daily
calibration rule, the resulting diagnostic declares inside on only
14 forecasts. All 14 encounter a measured departure greater than 0.5 K.
Those false declarations occur on two days. The endpoint rule
makes 30 declarations, 18 false across 14 days.
[NIST hourly data](https://pages.nist.gov/netzero/data.html)

| Score at the issue time | Matched Year 2 peak MAE (K) | Inside declarations | False declarations | Days with any false declaration |
|---|---:|---:|---:|---:|
| Absolute twelve-hour forecast change | 0.454 | 30 | 18 | 14 of 132 |
| Largest absolute forecast at 1, 3, 6 or 12 h | 0.442 | 5 | 1 | 1 of 132 |
| Direct forecast of the twelve-hour peak | 0.300 | 14 | 14 | 2 of 132 |

Neither alternative meets the registered joint criterion of increasing
declarations over the endpoint rule while keeping false declarations on
no more than 10% of days. The multi-lead maximum has four correct inside
declarations, compared with twelve for the endpoint. The direct peak fit
has zero. For the 337 full Year 2 days, the endpoint, multi-lead and
direct peak rules make 62, 18 and 23 declarations with 34, 7 and 23 false,
respectively. The matched months are part of that period.

All thresholds come from February–June Year 1. The strict cutoff at
rank 14 of 143 days is **0.207 mK** for the endpoint, **10.391 mK**
for the maximum of four forecasts and **359.980 mK** for the direct
peak. Each incurs false declarations on 13 calibration days.
The two direct fits each use 4,207 earlier windows. They use the same
stale room, outdoor and equipment averages as the frozen forecasts.
The direct fit minimizes squared error over all training windows, so the
quality of its lowest predictions is assessed separately by the held-out
decision counts.

The audit checks actual time labels, all three measured covariates and
all twelve future averages for every training and evaluation role.
The results describe this house during its recorded operating periods.
Subhourly temperature extrema and prospective error rates remain open.
[Method](../../../../successors/nist-room-peak-forecast-v1/README.md) ·
[Exact results](../../../../successors/nist-room-peak-forecast-v1/results/study.json) ·
[Verification](nist-room-peak-forecast-verification.json)
