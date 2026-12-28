# Delayed residual feedback improved one-hour NIST forecasts in both rooms

The rule selected in Year 1 lowered Year 2 one-hour mean absolute error (MAE)
from **146.123 to 140.516 mK** in the living room and from **138.566 to
134.329 mK** in the main bedroom with timely outdoor and HVAC inputs. The
predeclared criterion required improvement in both rooms on issue times in
February through June. Each room contributed 3,358 forecasts. These are
retrospective scores from two operating years of the same test dwelling.
[NIST archive](https://pages.nist.gov/netzero/data.html) ·
[Frozen protocol](../../../../successors/nist-room-residual-update-v1/protocol.json)

## Transfer and feedback latency

All MAE changes below are corrected minus base in mK, so negative values
denote improvement. Both forecast arms retain a one-hour-old room reading.
The delayed-driver arm also uses one-hour-old outdoor and HVAC inputs. The
same Year 1 policy applies at both Year 2 feedback lags.

| Room | Lead | Drivers | Selected estimate and gain | Year 1 delta | Year 2 delta, 1 h lag | Year 2 delta, 4 h lag |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| Living room | 1 h | Delayed | Same-regime 168 h median × 0.5 | −3.171 | −3.092 | −2.676 |
| Living room | 1 h | Timely | Same-regime 168 h median × 0.5 | −3.642 | −5.608 | −5.022 |
| Main bedroom | 1 h | Delayed | Same-regime 168 h median × 0.5 | −0.694 | −2.527 | −2.303 |
| Main bedroom | 1 h | Timely | Pooled 24 h median × 0.5 | −0.893 | −4.237 | −3.515 |
| Living room | 12 h | Delayed | Same-regime 168 h median × 1 | −10.617 | +4.655 | +4.843 |
| Living room | 12 h | Timely | Same-regime 168 h median × 1 | −18.216 | −1.559 | −1.187 |
| Main bedroom | 12 h | Delayed | Pooled 24 h median × 0.5 | −6.088 | −5.005 | −5.718 |
| Main bedroom | 12 h | Timely | Pooled 24 h median × 0.5 | −5.830 | −5.009 | −5.514 |

With one-hour feedback release, the timely one-hour update reduced daily MAE
on 96 of 143 UTC days in the living room and 85 in the bedroom. The other
days include one tie per room. Bedroom MAE increased by 1.243 mK in June
2015. All pooled scores retain the original UTC month filter, which includes
five one-hour issues in the short February 2016 tail. Across the full Year 2
roster, the timely one-hour changes were −5.692 and −3.779 mK. After both
arms were corrected, the delayed-driver forecast still had 7.990 mK lower
one-hour MAE in the living room.

At twelve hours, the delayed-driver living-room correction worsened MAE
even though it improved the Year 1 score. Its signed bias moved from
7.888 to −19.775 mK. The timely update reduced pooled twelve-hour MAE by
1.559 mK in that room while increasing it by 22.790 mK in April 2015 and
6.611 mK in June. Year 2 had 3,308 scored long-lead issues per room in the
matched months. The full monthly results, biases and paired day counts
are retained with the selection and study output.
[Year 1 selection](../../../../successors/nist-room-residual-update-v1/results/selection.json) ·
[Year 2 study](../../../../successors/nist-room-residual-update-v1/results/study.json)

## Method and applicability

Admission and pre-quantization forecast metrics reproduce the frozen transfer
study. The update acts only after a prior forecast's target hour ends and the
specified feedback lag passes. Candidate histories use uncorrected signed
residuals and restart for each test year. Each correction subtracts a bounded
and scaled estimate of recent bias. The HVAC power regime uses the reading
available at each donor or current issue. The Year 1 selection file was
written before computing the Year 2 corrections, and the replay checks both
files byte for byte. The audit rebuilds release windows from timestamps and
checks correction hashes, candidate order and all score partitions.
[Inherited transfer](nist-room-transfer-verification.json) ·
[Verification](nist-room-residual-update-verification.json)

Scores condition on windows retained by the inherited retrospective channel
and gap screens. Feedback lags are imposed on the archive. The test years
share a dwelling, and overlapping forecast windows limit the interpretation
of paired days. The evidence qualifies an hourly forecasting correction for
these records. Measured feedback arrival, evaluation at new dwellings and
thermal control or energy effects remain open.
