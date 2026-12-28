# Correct and false temperature declarations on the same delivery tape

The [variable feedback study](../nist-room-variable-feedback-v1.0.1/README.md)
reports marginal extrema of daily minus shared correct and false
room-hours. This study conditions each correct-call endpoint on
an attainable false-call difference. The two policy arms see a
single feedback delivery hour whenever both issue the same call.

At a state, keep the smallest and largest remaining correct-count
difference for every reachable remaining false-count difference.
One decision group adds its two count differences to every
attainable successor entry. For identical states and count
differences, the two extrema suffice for all possible continuations.
Every retained endpoint has an actual delay tape.

Monthly ledgers reset on the target-month partition. For each
campaign-level false difference, combine monthly rows whose false
differences sum to that value. Add their correct-count minima or
maxima on the same choice of rows. The reported intervals enclose
the attainable correct differences and their endpoints attain.
Intermediate integer counts may have gaps.

The independent checker reconstructs eligibility from the archive,
propagates prefix bounds through release-band multisets, and
replays each endpoint with literal timestamped reservations. It
enumerates the Cartesian product of the monthly count rows to
check the campaign-level bounds.

Run run_tradeoff.py with seal, then capture with the printed
freeze digest. Replay and audit take the freeze and study digests.
Actual communication delays and field decisions need independent
evidence.
