# How many late confirmations reverse the NIST room-hour comparison?

With positive breach-alert delays, the shared monthly pool
needs at least **three late confirmations** to beat daily
reservations while issuing no more false calls overall.
At that minimum count, **15 added confirmation hours** suffice.
The same tape gives the shared pool **22 correct and 10 false**
calls and daily reservations **21 correct and 10 false**.
[Exact paired tape and costs](../../../../successors/nist-room-confirmation-cost-v1/results/study.json)

The comparison uses all 377 eligible calls and the sealed Year 1
thresholds. It keeps two false dates and four false room-hours
per month under both policies. Each shared call receives one
modeled delivery time. Breach alerts may be delayed by 1–24 hours
and carry no charge in the confirmation cost. With every
confirmation immediate, daily reservations give 20 correct and
nine false calls while the shared pool gives 13 correct and ten
false calls.
[Prior variable-delay comparison](nist-room-feedback-tradeoff-findings.md) ·
[Registered method](../../../../successors/nist-room-confirmation-cost-v1/README.md)

| Minimum correct-call gain for the shared pool at equal false counts | Fewest late confirmations | Least total added hours at that count | Correct calls, shared / daily | False calls, shared / daily |
|---:|---:|---:|---:|---:|
| 1 | 3 | 15 | 22 / 21 | 10 / 10 |
| 5 | 3 | 26 | 22 / 17 | 10 / 10 |
| 10 | 11 | 102 | 23 / 13 | 10 / 10 |
| 13 | 19 | 174 | 25 / 12 | 10 / 10 |

For the first reversal, the retained confirmations add one hour
to the report due May 7 at 02:00 UTC, 13 hours to the report
due May 9 at 12:00 UTC, and one hour to the report due
June 15 at 02:00 UTC. May has two shared false calls and three
daily false calls. June has four shared and three daily false
calls. This is a campaign-level equality with the same monthly
caps on each policy.

The independent audit checked 69,537 forward states, 134
monthly tapes and 164 exact campaign cost minima. The isolated
replay reproduced the capture byte for byte. All 23 unit
tests, the 1,296 base trajectory rows, 31,104 thermal ledger
intervals and the 26-envelope FND-01 validation passed.
[Verification](nist-room-confirmation-cost-verification.json)

The hours are minimized after the number of late confirmations.
They are a sum of delays across reports. The result gives
deterministic sensitivity on the archived rooms. Live delay
distributions, subhourly temperature and building transfer
remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_nist_room_confirmation_export.py \
  --freeze-sha256 1ba1e996ecaf7bbc56b0c376aceb342c2299610d53beeef7450496d9aaef96f9 \
  --study-sha256 4fd244cd57c9424292738345084764718e4551a1a6515b2228967d6c4a338822 \
  --replay-python python3.11 --audit-python python3.12
```
