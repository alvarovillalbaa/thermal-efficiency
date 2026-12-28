from collections import namedtuple
from datetime import datetime, timedelta, timezone
import unittest

from audit_risk import partition_tree
from risk_policy import block_delta, fit, inputs, requests, tail_cutoffs


class SchedulerTests(unittest.TestCase):
    def test_split_matches_direct_costs_and_tie_order(self):
        examples = [((n, n), cost) for n, cost in enumerate((8, 6, -2, -4, -3))]
        tree = fit(examples, 2, 2)
        direct = [(x, max(-d, 0), max(d, 0)) for x, d in examples]
        self.assertEqual(tree, partition_tree(direct, 2, 2))
        self.assertEqual((tree["feature"], tree["at_most"]), (0, 1))
        self.assertTrue(tree["lower"]["first"])
        self.assertFalse(tree["upper"]["first"])

    def test_constant_tied_cost_prefers_later(self):
        tree = fit([((3,), 9), ((3,), -9)], 3, 1)
        self.assertEqual(tree, {"first": False, "blocks": 2, "late_minus_early": 0})

    def test_no_radiant_or_future_reads_for_routing(self):
        stamp = datetime(2013, 12, 1, 12, tzinfo=timezone.utc)
        hour = timedelta(hours=1)
        air = namedtuple("Air", "start drivers")
        sample = air((22, 21), (8, 0, 0))

        class IssueOnly(dict):
            def get(self, issue):
                if issue not in (stamp, stamp - hour):
                    raise AssertionError("read outside the causal view")
                return super().get(issue)

        tape = IssueOnly({stamp: sample, stamp - hour: sample})
        self.assertEqual(inputs(tape, stamp), (12, -27, 0, 0, 0, 0, 1))
        calendar = [(stamp, stamp + hour)]
        self.assertEqual(list(requests(calendar, tape, {"first": True})), [stamp])
        del tape[stamp - hour]
        self.assertEqual(list(requests(calendar, tape, {"first": True})), [stamp + hour])

    def test_strict_tail_exceedances_and_rank(self):
        rows = {0: ((4, -5), (-1, 2)), 1: ((8, -2), (-9, 3))}
        self.assertEqual(tail_cutoffs(rows, (0, 1), 1), (10, 4))
        self.assertEqual(block_delta(rows, (0, 1), (8, 2), 100), 308)


if __name__ == "__main__":
    unittest.main()
