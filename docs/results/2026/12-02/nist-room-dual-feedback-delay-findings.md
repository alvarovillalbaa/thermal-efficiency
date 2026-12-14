# The room-hour allocation comparison depends on prompt breach alerts

On the 132 matched NIST Year 2 target days, the shared monthly
pool's advantage in the primary comparison can disappear with
any positive delay in first-breach alerts. With zero added delay
on both feedback channels, the shared pool retains **26 correct
calls**, versus **20** with the daily allocation, and both make
nine false calls. With any fixed positive alert delay through
24 hours, the daily allocation retains more correct calls and
no more false calls at **every** tested confirmation delay.
[Method](../../../../successors/nist-room-dual-feedback-delay-v1/README.md) ·
[Earlier equal-delay comparison](nist-room-hour-budget-findings.md)

The primary comparison uses the direct 12-hour peak forecast
and Year 1 cutoffs by month and room. Each policy allows at most
four false room-hours and two false target dates per UTC month.
The daily policy further limits each affected date to two false
room-hours.

| First-breach alert delay (h) | Correct-confirmation delay (h) | Shared correct / false | Daily correct / false |
|---:|---:|---:|---:|
| 0 | 0 | 26 / 9 | 20 / 9 |
| 0 | 6 | 29 / 11 | 23 / 10 |
| 1 | 0 | 13 / 10 | 20 / 9 |
| 6 | 6 | 17 / 12 | 23 / 10 |
| 0 | 24 | 16 / 10 | 18 / 11 |
| 24 | 24 | 10 / 11 | 18 / 11 |

With immediate first-breach alerts, the shared pool retains more
correct calls when the confirmation delay is in `[0, 12]`,
`(14, 17]` or `(18, 23]` hours. It leads in only 21 of the 625
first-breach delay-class pairs. The daily policy leads in all
625 pairs when alerts wait until the path endpoint. With pooled
Year 1 cutoffs for the same direct forecast, the shared pool
retains more correct calls in every delay pair under both clocks.
It also makes more false calls in most of those cases.
[Exact delay grids and issued-call digests](../../../../successors/nist-room-dual-feedback-delay-v1/results/study.json)

The zero-delay boundary comes from the hourly issue and release
rule. At an issue hour, an alert available at that same hour can
change admission. Any positive delivery delay moves that alert
past the issue. The zero class is a single point, so the count
of delay-class pairs is descriptive and carries no probability
interpretation. Continuous temperature between the archived
hourly means and delays varying from alert to alert remain open.

All 15,000 replays met the two counting caps. Worst single-hour
excess in the primary comparison stayed at 3.095 K beyond the
0.5 K band. The independent audit matched 2,612,500 forecast
decisions, reconstructed the 6,336 issue roles, and checked all
72 inherited equal-delay checkpoints. The capture replayed byte
for byte in a read-only Gitless export. Transfer to other
buildings, live telemetry and energy use remain open.
[Verification](nist-room-dual-feedback-delay-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_nist_room_dual_delay_export.py \
  --freeze-sha256 da0ae00cbf8a599d9b15acdedd2545f4bbfb2f1308043afcb24266f1dc449c15 \
  --study-sha256 485dcce17ec419c1757889def058587126db2b9dc68ac6f382bd68e1598ed111 \
  --replay-python python3.11 --audit-python python3.12
```
