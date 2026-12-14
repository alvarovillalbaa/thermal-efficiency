# Outdoor temperature and one-hour room forecasts at NIST

The outdoor–indoor gradient lowered mean and maximum absolute
error in both rooms on the held-out low-power cohort. Compared
with persistence, mean error fell by **0.0131 K** in the living
room and **0.0076 K** in the master bedroom. Each room had
1,431 training pairs and 1,500 held-out pairs from the same hours.
[Official dataset](https://pages.nist.gov/netzero/data.html) ·
[Registered protocol](../../../../successors/nist-room-drift-v1.0.1/protocol.json)

| Room | Persistence MAE (K) | Constant-drift MAE (K) | Gradient MAE (K) | Persistence max (K) | Gradient max (K) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Living room | 0.1215 | 0.1180 | 0.1084 | 1.4232 | 1.3688 |
| Master bedroom | 0.1165 | 0.1153 | 0.1089 | 1.7295 | 1.6753 |

The bedroom improved over both baselines in every evaluated month.
The living room improved through May. In June its gradient MAE rose
to 0.1225 K versus 0.1070 K for persistence, over 64 pairs.
The gradient coefficients fitted to the first six months were
0.01407 and 0.01397 for the living room and bedroom. They are
regression parameters for an hourly temperature increment in a
building with additional unmeasured heat flows.

## Measurement and transfer

Both new Year 1 environment files match the NIST index by byte count,
SHA-256 and MD5. Their timestamps join all 8,761 archived HVAC labels
one to one. The extra endpoint and the edge across the split remain
in the pair accounting. Models fitted on July through December 2013
carry into January through June 2014 without re-fitting.

Only the origin's room and outdoor temperatures enter prediction.
The two adjacent power reports serve as a retrospective selection
rule. Both HVAC channels had to be nonnegative and their sum at most
200 W at each label. There were 2,802
test pairs above that limit, 27 with missing channels and 13 outside
the registered temperature screens. These are hourly reported
averages in one facility with prescribed virtual occupancy.

The result informs low-power temperature forecasting under this
measurement boundary. It leaves delivered heat, compressor duty
within each hour, HVAC efficiency and the response to curtailment
unresolved. Applying the result to EN‑05 would need a matched
no-intervention baseline and evidence about service and rebound.
[NIST measurement article](https://doi.org/10.6028/jres.122.014)

## Verification

The initial calculation refused a truncated transcription of the
HVAC source digest before creating a result. Version 1.0.1 corrects
that digest using the NIST index and preserves the original freeze,
inputs and method. The audit reparses 43,805 selected fields,
verifies both fitted models from the exact training conditions,
and reconstructs 9,000 held-out predictions across the three arms.

[Acquisition](../../../../successors/nist-room-drift-v1/acquisition.json) ·
[First refusal and correction](../../../../successors/nist-room-drift-v1.0.1/deviation.md) ·
[Exact study](../../../../successors/nist-room-drift-v1.0.1/results/study.json) ·
[Independent audit](../../../../successors/nist-room-drift-v1.0.1/results/audit.json) ·
[Verification](nist-room-drift-verification.json)
