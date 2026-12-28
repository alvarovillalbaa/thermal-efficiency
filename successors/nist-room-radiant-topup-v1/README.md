# Extra radiant reads on top of the frozen one-per-block scheduler

Keep the [December-trained request tree](../nist-room-radiant-risk-v1/README.md)
and all its scheduled reads. Each previously skipped
issue can add one shared radiant request. At a read,
keep the frozen measured arm and invalid-sensor fallback.
At a skip, keep the frozen driver arm. The forecast
coefficients and test issue cohorts stay fixed.

For each room the existing limits give a budget for
summed absolute error and a budget for the number of
errors strictly above the allowed p95. An added request
changes those four costs at only its own issue. Treat
the reduction as an integer gain vector. For each
coordinate, the sum of the largest gains from `k`
requests gives a lower bound on the number of additions.
Construct complete witnesses by ranking the candidate
issues by several fixed weighted sums. The exact minimum
is certified whenever a feasible witness attains the
largest coordinate lower bound.

Compare a causal add-on under four progressive request
budgets. In block `b`, a budget of `p` permits at
most `floor(p * b)` added requests. A skipped issue
may use saved radiant measurements that were purchased
before that issue, current frozen weather and HVAC
drivers, and past and current air readings. Two trigger
scores compare the driver forecast against a carried
radiant-air gap or measure the largest recent air change.
Include an equal-budget control that accepts any issue
recorded on the issue-time driver tape. A request counts
even if neither radiant reading is usable.

Choose one threshold and score per budget on the late
December validation period, jointly across rooms and UTC
alignments. Persist the complete selection ledger before
writing test scores. Both test years were already used in
earlier research. The hindsight minimum uses realized
errors, and the causal replay assumes that the archive
issue labels represent data availability.

[NIST source](https://pages.nist.gov/netzero/data.html)

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_topup.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_topup.py --freeze-sha256 <pin> --study-sha256 <pin>
```
