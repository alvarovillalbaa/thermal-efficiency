"""Check simultaneous declarations and the release boundary."""

from datetime import datetime
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.with_name("nist-room-causal-budget-v1"))]
from room_budget import HOUR, PathCall, simulate


def call(end, room, breach=None):
    target = datetime.fromisoformat(end + "+00:00")
    excess = Q(1, 5) if breach is not None else Q(0)
    return PathCall(target-12*HOUR, target, room, breach, excess, excess)


class Reservations(unittest.TestCase):
    def test_same_issue_can_use_more_of_shared_month(self):
        cases = [call("2015-03-08T12:00", room, 1) for room in "ABC"]
        common = ("2015-03",)
        shared = simulate(cases, common, 2, 1, "shared_month", "first_breach", 0)["totals"]
        daily = simulate(cases, common, 2, 1, "per_day", "first_breach", 0)["totals"]
        self.assertEqual((shared["false_inside"], shared["max_false_room_hours_per_day"]), (2, 2))
        self.assertEqual((daily["false_inside"], daily["max_false_room_hours_per_day"]), (1, 1))

    def test_at_issue_release_allows_slot_reuse(self):
        cases = [call("2015-03-08T10:00", "A"), call("2015-03-08T22:00", "A")]
        a = simulate(cases, ("2015-03",), 2, 1, "per_day", "endpoint", 0)["totals"]
        b = simulate(cases, ("2015-03",), 2, 1, "per_day", "endpoint", 1)["totals"]
        self.assertEqual((a["correct_inside"], a["room_budget"]), (2, 0))
        self.assertEqual((b["correct_inside"], b["room_budget"]), (1, 1))

    def test_pending_label_charged_to_target_month(self):
        cases = [call("2015-03-31T23:00", "A", 1), call("2015-04-01T00:00", "A", 1)]
        got = simulate(cases, ("2015-03", "2015-04"), 1, 1, "shared_month", "endpoint", 24)
        self.assertEqual([x["false_inside"] for x in got["months"].values()], [1, 1])


if __name__ == "__main__":
    unittest.main()
