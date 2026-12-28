# Either NIST allocation can gain correct calls at equal false counts

When every breach alert has a positive delay and confirmation
delays vary, the shared monthly pool can record **25 correct
and 10 false calls** while daily reservations record **12 correct
and 10 false calls** on the same delivery tape. On another
admissible tape, daily reservations record **27 correct and
10 false calls** while the shared pool records **eight correct
and 10 false calls**. The resulting comparison spans 13 fewer
to 19 more correct calls for daily reservations at equal false
counts. Fully variable alerts widen that range to 21 fewer
to 19 more.
[Conditional bounds and witness counts](../../../../successors/nist-room-feedback-tradeoff-v1/results/study.json)

The comparison keeps the 377 eligible 12-hour inside-band calls
and the sealed Year 1 thresholds. Both policies cap each month
at two false dates and four false room-hours. The shared policy
reserves from one monthly pool. The daily policy allocates two
slots per target date under the same monthly limits. Feedback
reaches both policies at the same time whenever both issue the
same call. Each correct-count interval below encloses the
attainable values and both endpoints attain.
[Inherited policy and feedback domains](nist-room-variable-feedback-findings.md) ·
[Conditional method](../../../../successors/nist-room-feedback-tradeoff-v1/README.md)

| Delay domain | Daily minus shared correct calls at equal false counts | Best daily gain with no extra false calls overall | Best shared gain with no extra false calls overall |
|---|---:|---:|---:|
| Immediate alerts and confirmations | −6 | −6 | 6 |
| Positive alert delays, immediate confirmations | Equal false counts unattainable | 7 | Condition unattainable |
| Positive alert delays, variable confirmations | −13 to +19 | 19 | 13 |
| Alerts and confirmations both variable | −21 to +19 | 19 | 21 |

Negative gain means fewer correct calls. With positive alert
delays and variable confirmations, imposing the no-extra-false
condition **in every month** lowers the best daily gain to 18.
The shared policy cannot match the daily policy's false count
in June, where daily reservations always have one fewer false
call. Under fully variable timing, the month-by-month maxima
are 18 for daily reservations and 21 for the shared pool.
These checks use the same exact monthly conditional rows.

The independent audit rebuilt the source eligibility roster,
checked twelve month-and-delay subproblems and replayed every
saved monthly tape with its actual delivery hours. It also
checked each inherited constant-delay result in its correct
false-count interval. The study describes two policy replays
on the archived room-temperature paths. Live timing, subhourly
temperature and generalization to other buildings remain open.
[Verification](nist-room-feedback-tradeoff-verification.json)

## Reproduce the verification

```sh
freeze=94f93b95628b699f9aeda9a57f06011efffca2043908f34ad7fd2d5a1442f794
study=bcafdaebbff5966cdb92b3bb2aaaa669a355c612f4a267d22e0e74867dd407fb
python3.12 -B tools/verify_nist_room_tradeoff_export.py --freeze-sha256 "$freeze" --study-sha256 "$study" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
