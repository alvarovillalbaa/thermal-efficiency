# One-hour temperature decisions calibrated by whole day

The [daily interval study](../nist-room-day-bands-v1/README.md) asked
whether an interval lies within ±0.5 K of a stale room reading. Here
the decision rule directly scores that diagnostic predicate with the
frozen forecasts. It declares that the room stays within the limit
or abstains. Both rooms retain the earlier complete-day admission at
both leads. Decisions use only the 48 one-hour roles on each day.
[NIST test-house archive](https://pages.nist.gov/netzero/data.html)

On a calibration day, find the smallest absolute predicted change
among actual excursions. This is the first score that would allow an
incorrect inside decision. A day with no actual excursions contributes
positive infinity. For a daily error budget `α` on `n` calibration days,
use the `floor(α*(n+1))`-th smallest of these day scores as the
threshold. Accept scores strictly below that threshold, including
when recorded scores tie. A zero rank accepts no score. For the
room-specific rule, allocate half of `α` to each room and use the same
rank procedure separately. Only Year 1 determines the thresholds.

Report whole-day errors over every complete day, whole-day errors over
days receiving a decision, and false decisions over decisions made.
The same counts separately for each room locate transfer failures.
An independent audit derives the cutoffs by recounting ranks and
checks the results by searching sorted lists of endpoint scores.

The registered budgets are calibration targets. The observed NIST days
overlap across forecasts, and the two years are different operating
periods in the same dwelling. The results leave transfer to another
house, occupied comfort and equipment decisions unresolved.
