# One-hour room decisions after abstention

The shared rule calibrated at a 10% daily error target issued **245
inside declarations** out of 6,336 one-hour room targets in the
matched Year 2 months. Four declarations were false, each on a
different day. The error appeared on **4 of 132** complete days,
or **4 of 94** days receiving at least one declaration.
[NIST test-house archive](https://pages.nist.gov/netzero/data.html) ·
[Earlier interval comparison](../11-25/nist-room-day-bands-findings.md)

The rule used the frozen age-aware forecast and declared that the
measured value would stay within ±0.5 K of the stale reading only
when the absolute forecast change was below the Year 1 cutoff of
about **2.410 mK**. Year 1 had 13 days with a false declaration out
of 143 complete calibration days under the same cutoff. The two
years came from separate operating periods of the same test house.

| Age-aware rule, matched Year 2 | Inside declarations | False declarations | Days with any decision | Days with a false declaration |
| --- | ---: | ---: | ---: | ---: |
| Shared threshold at a 5% daily target | 81 | 2 | 55 | 2 |
| Shared threshold at a 10% daily target | 245 | 4 | 94 | 4 |
| Shared threshold at a 20% daily target | 681 | 17 | 119 | 14 |
| Separate room thresholds at a 10% total daily target | 198 | 4 | 87 | 4 |

At the registered 10% shared cutoff, the bedroom accounts for 158
declarations and three false declarations. The living room accounts
for 87 and one. With the same cutoff in the full Year 2 period, the
rule made 613 declarations and 13 errors on 13 of 337 complete days.
For context, the earlier age-aware joint bands abstained at all
one-hour roles in the matched months. The marginal bands made
5,991 inside declarations with 193 false declarations.
[Exact thresholds and per-day counts](../../../../successors/nist-room-excursion-gate-v1/results/study.json)

The audit independently recounted 18 thresholds and 352,512 endpoint
classifications from the inherited forecasts. The 132 matched days
are a subset of the 337 full-period days. Each retained day has 24
targets in both rooms at both inherited leads, and decisions are
evaluated at one hour only. Eighteen matched calendar days remain
outside the comparison because their targets are incomplete or absent.
[Method](../../../../successors/nist-room-excursion-gate-v1/README.md) ·
[Verification](nist-room-excursion-gate-verification.json)

The threshold gives a retrospective tradeoff between declarations and
errors under the recorded conditions. Daily dependence and operating
changes remain. The ±0.5 K rule measures change from a stale reading,
with transfer to other houses and occupied comfort still open.
