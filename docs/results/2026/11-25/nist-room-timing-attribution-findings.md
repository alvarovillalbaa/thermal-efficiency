# NIST room forecast timing and coefficient transfer

At one hour in the living room, the original timely-driver forecast
went from a **5.324 mK MAE reduction** in Year 1 to a **10.505 mK
increase** in Year 2 relative to the original delayed-driver arm.
The exact February–June shift of **+15.829 mK** splits into **+7.533
mK** for using the other fitted coefficient card, **+7.116 mK** for
using newer HVAC inputs and **+1.180 mK** for newer outdoor weather.
The same analysis gives a **+7.860 mK** shift in the bedroom, where
the small original benefit persists in Year 2.
[Frozen protocol](../../../../successors/nist-room-timing-attribution-v1/protocol.json) · [NIST measurements](https://pages.nist.gov/netzero/data.html)

| Room, one-hour forecast | Year 1 original MAE difference (mK) | Year 2 original MAE difference (mK) | Weather contribution to year shift (mK) | HVAC contribution to year shift (mK) | Coefficient contribution to year shift (mK) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Living room | −5.324 | +10.505 | +1.180 | +7.116 | +7.533 |
| Primary bedroom | −8.530 | −0.670 | +1.501 | +2.828 | +3.530 |

Negative differences favor the newer-input forecast. Each original
difference compares the same 3,555 issues in Year 1 or the same
3,358 issues in Year 2. In the Year 2 living room, supplying both
newer inputs to the old card lowers MAE from 0.13562 to 0.13433 K.
Giving those same inputs to the timely-trained card raises MAE to
0.14612 K. This swap holds the issue roster, stale room observation
and endpoint constant. [All eight forecast arms](../../../../successors/nist-room-timing-attribution-v1/results/study.json)

## Power-regime mix

| Room, one-hour forecast | Change in month and regime frequency (mK) | Change within matched cells (mK) | Low-support cell contribution (mK) |
| --- | ---: | ---: | ---: |
| Living room | +3.635 | +8.547 | +3.646 |
| Primary bedroom | +1.098 | +5.389 | +1.373 |

The matched month-by-regime cells cover 3,455 Year 1 issues and
3,218 Year 2 issues per room. Grouping by power regime alone
covers every issue. In that grouping the living-room shift splits
into +2.333 mK from frequency and +13.497 mK within regimes.
For transitions from at or below 200 W to above 200 W, the original
living-room contrast goes from −62.532 to +54.380 mK on 114 and
121 issues, respectively. The older cohort has fewer high-to-high
issues, and the original forecast difference also worsens within
that regime. [All power and month cells](../../../../successors/nist-room-timing-attribution-v1/results/study.json)

At twelve hours, the matched-month cross-year shifts are
−0.420 mK in the living room and −0.105 mK in the bedroom.
Both living-room cards set the outdoor-gradient coefficient to
zero at that horizon. The lack of a weather timing contribution for
those fits follows from that coefficient.

The factorial calculation accounts for all six orders of changing
the inputs and card. The power-regime calculation accounts for both
orders of changing frequency and within-cell losses. The two views
each sum to the same observed year shift. The operating regimes
refer to electrical power, while the house configuration and other
drivers also vary between years. The results describe these archived
forecasts. Different houses, observed delivery delays and results
under changed controls remain unverified. [NIST test years](https://www.nist.gov/publications/performance-data-nist-net-zero-energy-residential-test-facility) · [Verification](nist-room-timing-attribution-verification.json)
