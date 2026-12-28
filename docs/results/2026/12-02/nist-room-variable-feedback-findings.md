# Variable feedback can reverse the room-hour allocation comparison

The earlier NIST replay favored daily reservations when every breach
alert had the same positive delay. Allowing delays to vary by forecast
changes the result. With every breach alert still delayed and correct
confirmations allowed to vary through 24 hours, a shared monthly pool
can retain **29 correct and 11 false calls**, while daily reservations
retain **11 correct and nine false calls** on the same delivery tape.
With immediate confirmations, daily reservations keep seven more
correct calls and one fewer false call for every positive-alert tape.
[Frozen experiment](../../../../successors/nist-room-variable-feedback-v1/protocol.json) ·
[Constant-delay predecessor](nist-room-dual-feedback-delay-findings.md)

| Allowed delay per call | Exact daily minus shared correct calls | Exact daily minus shared false calls |
|---|---:|---:|
| Immediate alerts and confirmations | −6 | 0 |
| Positive alert delays through 24 h, immediate confirmations | +7 | −1 |
| Positive alert delays through 24 h, confirmations 0–24 h | −18 to +19 | −3 to +1 |
| Alerts and confirmations 0–24 h | −23 to +19 | −3 to +2 |

Each column gives marginal extrema over a shared delivery tape. An
endpoint in one column may require different delays from an endpoint
in the other. The 377 eligible forecasts use the direct peak score
and separate Year 1 cutoffs. The policy issues a 12-hour inside-band
declaration, and its feedback is a first observed breach or confirmation
at the path endpoint. Each case uses the same four-false-room-hour and
two-false-date monthly caps. Daily reservations also allow at most two
false room-hours per target date.
[Exact results and attaining tapes](../../../../successors/nist-room-variable-feedback-v1.0.1/results/study.json)

With positive breach delays and variable confirmations, May accounts
for most of the reversal. The daily policy ranges from 22 fewer to
seven more correct calls in May. It consistently has one fewer in
April and between five and 13 more in June.

The first capture exceeded 250,000 cached states for a monthly problem
before writing results. The successor grouped decisions at equal issue
hours and deferred delivery choices until they could affect a decision.
The largest monthly search used 174,016 grouped states. Both versions
admit the same timing and decision model.
[Preserved first failure](../../../../successors/nist-room-variable-feedback-v1/results/failure.json) ·
[Grouped method](../../../../successors/nist-room-variable-feedback-v1.0.1/README.md)

The independent audit rebuilt all 6,336 archived forecast roles,
verified all 12 month-and-delay subproblems and replayed all 48 extremal
tapes. The final verifier uses forward reachability over multisets of
equivalent release bands and separately replays each saved tape with its
actual delivery hours. The first export replay passed. Its ungrouped
forward audit was stopped after the multiset audit verified all results.
The final read-only Gitless export repeated both checks. The 22 native
unit tests and original 1,296-row verifier passed.
[Verification](nist-room-variable-feedback-verification.json)

The comparisons describe admissible delays on the same recorded
hourly paths. Live timing distributions, subhourly temperature, other
buildings and consequences of acting on the calls remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_nist_room_variable_delay_export.py \
  --freeze-sha256 e84631218a0f90674ef3529b075091f0c00e19d30e22780a2f89e486cc578e4c \
  --study-sha256 136c5de34dffb35160be5ba7aefabdfcb14b0bf7a7180f9cb02672cd6bb2a6db \
  --replay-python python3.11 --audit-python python3.12
```
