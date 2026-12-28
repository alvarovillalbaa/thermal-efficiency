"""Fixtures for atomic score ties and date-union optimization."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_frontier import independent_family
from frontier import measure,select


class FrontierTests(unittest.TestCase):
    def test_two_room_errors_use_one_unit_on_the_same_date(self):
        rows=[("2020-02-01",room,1,True) for room in ("a","b")]+[
            ("2020-02-02",room,2,False) for room in ("a","b")]
        result=select(rows,"month_room",2,1)
        self.assertEqual(result["frontier_by_day_allowance"],[[0,0,0],[2,2,1],[2,2,1]])
        self.assertEqual(result,independent_family(rows,"month_room",2,1))

    def test_equal_scores_cannot_be_split(self):
        rows=[("2020-02-01","a",0,True),("2020-02-02","a",0,False)]
        result=select(rows,"global",2,0)
        self.assertEqual(result["thresholds_K"],{"*":None})
        self.assertEqual(result["frontier_by_day_allowance"][1],[1,1,1])
        self.assertEqual(measure(rows,result["thresholds_K"],"global")["declarations"],0)

    def test_months_share_budget_but_never_share_dates(self):
        rows=[("2020-02-01","a",1,True),("2020-02-02","a",2,False),("2020-03-01","a",1,True),
              ("2020-03-02","a",2,False),("2020-03-02","a",3,False)]
        result=select(rows,"month",4,1)
        self.assertEqual(result["thresholds_K"],{"02":None,"03":3})
        self.assertEqual(result,independent_family(rows,"month",4,1))
