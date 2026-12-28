"""A month cannot spend unused false-day budget from another month."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_guard import optimize


class GuardTests(unittest.TestCase):
    def test_budget_is_floored_on_each_month(self):
        rows=[("2020-02-01","a",1,True),("2020-02-02","a",2,False),
              ("2020-03-01","a",1,False),("2020-03-02","a",2,False)]
        result=optimize({"per_month_error_budget":"1/10"},rows,rows,{"02:a":2,"03:a":None})
        self.assertEqual(result["02"]["year1_fit_budget"],0)
        self.assertEqual(result["02"]["year2_guarded_transfer"]["correct_inside"],0)
        self.assertEqual(result["02"]["year2_prior_pooled_transfer"]["days_with_false_declarations"],1)
        self.assertEqual(result["03"]["year2_guarded_transfer"]["correct_inside"],2)
