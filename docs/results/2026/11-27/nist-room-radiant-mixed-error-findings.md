# Radiant schedules under both persistent bias and per-reading error

On the NIST Year 2 calendar, allowing **±5 µK** of independent
error at each reading reduces the **138-read, 19 h** schedule's
constant-bias allowance from **±358 to ±27 µK** per room.
The **139-read, 19 h** schedule falls from **±381 to ±48 µK**.
The two rooms may have different fixed offsets.
[NIST test-house records](https://pages.nist.gov/netzero/data.html) ·
[Constant-bias comparison](nist-room-radiant-bias-findings.md)

| Fixed schedule | Added reads | Bias allowance at zero per-reading error (µK) | At ±3 µK per reading | At ±5 µK per reading | Largest feasible per-reading error and the bias allowance there (µK) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived, 18 h | 146 | ±1,201 | ±1,198 | ±1,196 | ±77 and ±150 |
| Archived, 19 h | 140 | ±3 | Infeasible | Infeasible | 0 and ±3 |
| Radius-5 witness, 19 h | 139 | ±381 | ±190 | ±48 | ±5 and ±48 |
| Minimum-count radius-5 witness, 19 h | 138 | ±358 | ±172 | ±27 | ±5 and ±27 |

The two optimized 19 h schedules lose more constant-bias
allowance than the added reading error from the first
**1 µK** of independent error. At ±5 µK, a −28 µK common offset
in the master bedroom is enough for a compatible error sequence
to breach the 138-read schedule's absolute-error sum limit.
For the 139-read schedule the first failing offset is +49 µK
in the living room.

The archived 18 h schedule has a different limit. Its bias
allowance drops one-for-one with independent error through
±63 µK, where the first failure exceeds the living-room tail
count. At ±64 µK the first failure moves to the positive
living-room bias and the total absolute-error limit. By ±77 µK
only ±150 µK of constant bias remain.

The analysis retains all 3,232 one-hour issues, the original
requests and screening, and the same nominal hourly comparator.
Each result certifies every integer constant bias up to the
stated allowance plus a failing point at the next radius. The
error model applies after quantization. It leaves instrument
accuracy, optimal scheduling under joint errors and prospective
comfort control unresolved.
[Frozen method](../../../../successors/nist-room-radiant-mixed-error-v1/README.md) ·
[All integer frontiers](../../../../successors/nist-room-radiant-mixed-error-v1/results/study.json) ·
[Verification](nist-room-radiant-mixed-error-verification.json)
