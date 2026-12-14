from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from budget import Call, HOUR, simulate


def call(day, hour, breach, room="living_room", month=1):
    target = datetime(2020, month, day, hour, tzinfo=timezone.utc)
    return Call(target - 12 * HOUR, target, room, breach)


class CausalBudgetTest(unittest.TestCase):
    def test_confirmed_count_can_react_too_late(self):
        cases = [call(10, 23, 1), call(11, 0, 1)]
        for mode, wrong_days in (("observed_only", 2), ("reserved", 1)):
            result = simulate(cases, ["2020-01"], 1, mode, "endpoint", 0)
            self.assertEqual(result["totals"]["days_with_false_declarations"], wrong_days)
        faster = simulate(cases, ["2020-01"], 1, "observed_only", "first_breach", 0)
        self.assertEqual(faster["totals"]["days_with_false_declarations"], 1)

    def test_rooms_share_a_reserved_date_until_confirmed_false(self):
        cases = [call(10, 12, 1), call(10, 12, None, "master_bedroom"), call(10, 13, None)]
        early = simulate(cases, ["2020-01"], 1, "reserved", "first_breach", 0)
        later = simulate(cases, ["2020-01"], 1, "reserved", "first_breach", 6)
        self.assertEqual(early["totals"]["declare"], 2)
        self.assertEqual(early["totals"]["confirmed_false_day"], 1)
        self.assertEqual(later["totals"]["declare"], 3)
        self.assertEqual(later["months"]["2020-01"]["peak_committed_days"], 1)

    def test_correct_resolution_releases_at_the_exact_issue(self):
        cases = [call(10, 12, None), call(11, 0, 1)]
        early = simulate(cases, ["2020-01"], 1, "reserved", "endpoint", 0)
        later = simulate(cases, ["2020-01"], 1, "reserved", "endpoint", 6)
        self.assertEqual(early["totals"]["declare"], 2)
        self.assertEqual(later["totals"]["budget"], 1)

    def test_charges_the_target_month_with_concurrent_open_dates(self):
        cases = [call(31, 23, 1), call(1, 0, 1, month=2)]
        result = simulate(cases, ["2020-01", "2020-02"], 1, "reserved", "endpoint", 24)
        self.assertEqual(result["totals"]["days_with_false_declarations"], 2)
        self.assertTrue(result["all_months_within_cap"])
