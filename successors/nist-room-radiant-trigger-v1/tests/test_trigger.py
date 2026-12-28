from datetime import datetime, timezone
from fractions import Fraction as Q
from itertools import product
import unittest

from audit_trigger import hindsight
from trigger import HOUR, blocks, decision, errors, oracle, requests, stats


class TriggerTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2014, 2, 1, tzinfo=timezone.utc)

    def test_shifted_edge_blocks_cover_each_issue_once(self):
        start = self.start
        calendar = list(blocks(start, start + 4*HOUR, 1))
        self.assertEqual(calendar, [(start-HOUR, start), (start+HOUR, start+2*HOUR),
                                    (start+3*HOUR, start+4*HOUR)])

    def test_requests_are_committed_before_reading(self):
        start = self.start
        calls = []

        def risk(issue, cached):
            calls.append(("consider", issue, cached))
            return 5 if cached is None else 4

        def sample(issue):
            calls.append(("read", issue))
            return (2, 3)

        cal = list(blocks(start, start + 4*HOUR, 0))
        self.assertEqual(list(requests(cal, 5, risk, sample)), [start, start + 3*HOUR])
        self.assertEqual(calls, [("consider", start, None), ("read", start),
                                 ("consider", start + 2*HOUR, (start, (2, 3))), ("read", start + 3*HOUR)])

    def test_missing_poll_does_not_replace_last_complete_gap(self):
        start = self.start
        seen = []

        def risk(t, cached):
            seen.append(cached)
            return None

        cal = list(blocks(start, start + 6*HOUR, 0))
        list(requests(cal, 5, risk, lambda t: (1, 2) if t == start + HOUR else None))
        self.assertEqual(seen, [None, (start + HOUR, (1, 2)), (start + HOUR, (1, 2))])

    def test_hindsight_matches_exhaustive_schedules_with_partial_blocks(self):
        start = self.start
        cal = list(blocks(start, start + 6*HOUR, 1))
        rows = {start + i*HOUR: ((d,), (h,)) for i, (d, h) in enumerate(
            ((8, 9), (20, 8), (14, 3), (6, 7), (-11, -5), (15, 2))) if i != 3}
        scores = [stats(errors(rows, set(schedule), 0)) for schedule in product(*cal)]
        best = {k: min(s[k] for s in scores) for k in ("MAE_K", "p95_K")}
        self.assertEqual(oracle(rows, cal, 0), best)
        self.assertEqual(hindsight(rows, cal, 0), best)

    def test_selection_prioritizes_worst_normalized_margin(self):
        trials = [
            {"id": "worse_tail", "worst_penalties_K": {"MAE_K": Q(9, 1000), "p95_K": Q(23, 1000)},
             "sum_room_phase_mae_K": Q(1, 10)},
            {"id": "within_both", "worst_penalties_K": {"MAE_K": Q(10, 1000), "p95_K": Q(20, 1000)},
             "sum_room_phase_mae_K": Q(2, 10)},
        ]
        self.assertEqual(decision(trials, (Q(1, 100), Q(2, 100)))["id"], "within_both")
