import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_confirmation import DelayMonth
from audit_confirmation import forward


class ConfirmationCostTests(unittest.TestCase):
    def test_receipt_at_issue_counts_as_visible(self):
        rows = [(0,1,False,12),(13,1,False,25)]
        domains = {"breach":[1,24],"confirmation":[0,24]}
        model = DelayMonth(rows,domains,2,1,100)
        outcome = model.results(domains)["minimum_by_exact_deltas"]
        self.assertEqual(outcome["0/0"]["cost"],[0,0])
        self.assertEqual(outcome["0/-1"]["cost"],[1,2])
        self.assertEqual(outcome["0/-1"]["counts"],[2,0,1,0])
        independent,_ = forward(rows,domains,2,1,100)
        self.assertEqual(independent,{(0,0):(0,0),(0,-1):(1,2)})


if __name__=="__main__":
    unittest.main()
