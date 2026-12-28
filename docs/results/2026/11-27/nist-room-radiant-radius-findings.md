# Exact robust radius and minimum added radiant reads at 19 h

On the NIST Year 2 UTC alignment 0 calendar, the largest feasible
integer radius is **5 µK** when added requests must be separated by
at least 19 elapsed hours. At that radius exactly **138 added reads**
are necessary. The first uncertainty study's exclusion at 6 µK
supplies the upper endpoint. This successor verifies that proof,
finds a schedule at 5 µK and excludes every schedule with at most
137 additional requests at 5 µK.

The first witness at 5 µK uses 139 additions. Its replacement needs
138 additions on top of the 1,617 scored baseline requests. Across
3,232 scored issues, the 138-addition schedule has 750 µK of slack
in the living-room absolute-error sum and 276 µK in the bedroom sum.
The living-room tail count is exactly at the allowed maximum. The
bedroom tail has room for 15 more exceedances.

| Certificate | Radius | Additional reads | Result |
| --- | ---: | ---: | --- |
| Inherited 31,667-node exclusion | 6 µK | Unrestricted | Impossible |
| Initial witness | 5 µK | 139 | Feasible |
| Minimum-count witness | 5 µK | 138 | Feasible |
| New 3,993-node exclusion | 5 µK | At most 137 | Impossible |

The independent audit reevaluates the frozen model at both endpoints
of each perturbed reading and recomputes all four forecast budgets.
It checks the literal 138-request schedule and rebuilds the
tail-constrained prefix bounds for both exclusions. The original
3 µK budget exhaustion and the later exploratory runs remain recorded
in the study lineage.

These bounds apply to independently perturbed radiant inputs after
screening and quantization, a fixed baseline schedule and a nominal
hourly comparator. They describe hindsight feasibility on one
recorded calendar. Sensor calibration and prospective operation
remain open.

[Study](../../../../successors/nist-room-radiant-radius-v1/README.md) ·
[Certificates](../../../../successors/nist-room-radiant-radius-v1/results/study.json) ·
[NIST NZERTF archive](https://pages.nist.gov/netzero/data.html)
