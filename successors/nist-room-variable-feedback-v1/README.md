# Variable receipt delays in the NIST room-hour comparison

The earlier replay applies one common delay to all breach alerts and
one common delay to all confirmations. This successor allows a
different delay at each qualifying forecast. The selected delay is
shared when both policies issue that forecast. Candidate outcomes
come from the archived hourly temperature path, and neither policy
sees an outcome until its feedback is due.

All reservations belong to the forecast target's UTC month. The
monthly state problems can therefore be solved separately and their
extrema summed. A state's decisions depend on unresolved receipts,
settled false room-hour counts, and reserved dates. The exact search
merges histories with the same future choices. A known false date can
be counted without its identity once it precedes the current target
date and has no unresolved reports. Once a policy has two confirmed
false dates, it can issue nothing further in the month.

An hour-band representative is sufficient because all forecast
issues and undelayed receipts have integral UTC hours. When multiple
delays first become visible at the same issue, they have identical
effects. Witness tapes store the selected delay plus one in five bits
per eligible forecast index within each month. Unused entries are zero
and may take the earliest allowed delay.

The independent verifier reconstructs the forecast features and
reaches the policy states forward with score intervals. It replays
each saved tape chronologically and checks the same counting caps.

Run `run_variable_delay.py seal`, then use the method digest for
`capture`. Both digests are needed for `replay` and `audit`.
