# The twelve-hour endpoint misses recovered room temperature excursions

In the matched February–June Year 2 NIST records, **989 of 2,469
excursions (40.1%)** returned within ±0.5 K of the stale room reading
by the final hourly average. There were **6,336 eligible room forecasts**
on 132 complete UTC target days. The living room contributed 399
recovered excursions and the master bedroom 590.
[NIST indoor environment data](https://pages.nist.gov/netzero/data.html)

| Twelve-hour truth label | Year 1, matched months | Year 2, matched months | Year 2, full period |
|---|---:|---:|---:|
| Complete target days | 143 | 132 | 337 |
| Eligible room forecasts | 6,864 | 6,336 | 16,176 |
| Excursions at the final hourly average | 1,542 | 1,480 | 3,826 |
| Excursions at any hourly average | 3,493 | 2,469 | 6,546 |
| Excursions recovered by the final average | 1,951 | 989 | 2,720 |

Both decision rules used the absolute change from the same frozen
age-aware twelve-hour forecast. Using the 14th ranked error day of
143 Year 1 days, the endpoint calibration yielded a strict cutoff
of **0.268 mK**. Using every future hourly average in the truth label
lowered the cutoff to **0.207 mK**. The first rule had 13 Year 1
days with a false endpoint declaration and 19 with a false path
declaration. The second had 13 days with a false path declaration.

| Fixed rule applied in Year 2 | Inside declarations | False by endpoint | False by hourly path | Days with any declaration | Days with a false path declaration |
|---|---:|---:|---:|---:|---:|
| Endpoint calibration, matched months | 37 | 12 | 20 | 24 of 132 | 16 of 132 |
| Path calibration, matched months | 30 | 11 | 18 | 20 of 132 | 14 of 132 |
| Endpoint calibration, full period | 74 | 22 | 41 | 55 of 337 | 33 of 337 |
| Path calibration, full period | 62 | 18 | 34 | 48 of 337 | 28 of 337 |

The stricter cutoff in the matched months removed seven declarations,
including two that failed the path criterion. It still gave a wrong
inside declaration **18 of 30** times and had a false path declaration
on **14 of 132** days (10.6%), above the 10% calibration target. Across
the full period the latter count was **28 of 337** days (8.3%). The
matched period is part of that full year. These results give little
support for using the absolute endpoint change alone to check the
twelve-hour trajectory.

The experiment uses the archived hourly means and the same assumed
observation delay and screening as the forecast comparison. Excursions
within an hour remain unmeasured here. Calibration and evaluation days
come from different operating periods of one house and the forecast
windows overlap. The limits of this analysis are retrospective detected
changes from the stale reference.

The independent audit matched 23,040 stale references and 276,480 future
values by literal UTC labels in both indoor CSV files. It reproduced the
two strict thresholds and every daily and room count. Replay in a
temporary tree without Git produced the same result byte for byte.
[Method](../../../../successors/nist-room-path-gate-v1/README.md) ·
[Exact result](../../../../successors/nist-room-path-gate-v1/results/study.json) ·
[Independent audit](../../../../successors/nist-room-path-gate-v1/results/audit.json) ·
[Verification receipt](nist-room-path-gate-verification.json)
