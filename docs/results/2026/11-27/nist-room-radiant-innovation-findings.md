# Reusing the last radiant residual improves mean error and worsens the tail

The training window selected a residual that halves each hour,
with the original radiant screen and no separate magnitude cap.
On the unchanged shared trigger schedule, it lowers the worst
one-hour MAE increase from **15.157 to 11.090 mK** relative to
hourly radiant. The worst p95 increase rises from **38.338 to
56.025 mK**. Neither metric meets its 10 or 20 mK increase limit.
[Frozen study](../../../../successors/nist-room-radiant-innovation-v1.0.1/README.md) ·
[NIST measurements](https://pages.nist.gov/netzero/data.html)

| Predictor and shared schedule | Worst MAE increase (mK) | Worst p95 increase (mK) |
| --- | ---: | ---: |
| Driver-only between trigger requests | 15.157 | 38.338 |
| Last measured gap translated to current air, trigger | 13.583 | 84.581 |
| Selected decaying residual, trigger | 11.090 | 56.025 |
| Selected decaying residual, periodic first slot | 11.930 | 35.640 |

Each maximum spans both rooms, both years and both UTC alignments.
The request schedules, 3,437 Year 1 issues and 3,232 Year 2 issues
reproduce the predecessor. All 17 registered predictor cards fail
at least one test limit under the trigger. The selected correction
reduces mean error on one-hour-old skip states in both rooms in all
four trigger calendars. For two-hour-old states, the bedroom error
increases in both odd-alignment calendars.

## Continuous blend check

After observing the fixed-card results, vary one shared weight from
zero to one between the original and corrected air predictions.
Each signed error is affine in that weight. The MAE bound follows
by splitting the total absolute error at its sign changes. The p95
bound follows by counting the closed weight intervals where each
individual error falls inside its allowed band. The whole range
contains no weight satisfying the two test limits across all eight
room and calendar cases. A separate affine lower bound on total
absolute error refutes the MAE limit across the entire weight range
in five individual cases.
[Exact eligible weight sets](../../../../successors/nist-room-radiant-innovation-v1.0.1/results/blend.json) ·
[Replay method](../../../../successors/nist-room-radiant-innovation-v1.0.1/blend.py)

The first capture exhausted a metric iterator before writing a
training selection or any test score. Version 1.0.1 fixes the
aggregation and retains the original protocol and first marker.
This remains an archived one-house forecast comparison. Actual
telemetry release timing, other buildings, occupied comfort and
closed-loop energy effects remain open.
[First failure](../../../../successors/nist-room-radiant-innovation-v1/results/first-attempt-failure.json) ·
[Verification](nist-room-radiant-innovation-verification.json)
