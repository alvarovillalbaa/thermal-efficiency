from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_tradeoff import ConditionalMonth, campaign, no_extra_false
from audit_tradeoff import forward, monthly_bounds


def literal(rows,delays):
    histories = [[],[]]
    for (issue,day,bad,base),delay in zip(rows,delays,strict=True):
        for policy,history in enumerate(histories):
            pending = [d for due,d,_ in history if due>issue]
            failed = {d for due,d,false in history if false and due<=issue}
            used = sum(due>issue or false for due,_,false in history)
            if day not in failed and len(failed.union(pending,[day]))<=2:
                available = pending.count(day)<2 if policy else used<4
                if available:
                    history.append((base+delay,day,bad))
    shared,daily = histories
    counts = [sum(is_false==bad for _,_,is_false in history)
              for history in (shared,daily) for bad in (False,True)]
    return counts[3]-counts[1],counts[2]-counts[0]


class TradeoffTests(unittest.TestCase):
    def test_conditional_bounds_match_all_literal_tapes(self):
        rows = [(0,1,False,4),(1,1,False,3),(1,1,False,2),
                (3,1,True,6),(4,2,True,7),(5,2,False,8),(6,2,True,9)]
        delays = {"breach":[0,1],"confirmation":[0,1]}
        points = {literal(rows,d) for d in product((0,1),repeat=len(rows))}
        truth = {f:(min(c for z,c in points if z==f),max(c for z,c in points if z==f)) for f,_ in points}
        record = ConditionalMonth(rows,delays,2,2,1000).endpoints(delays)
        self.assertEqual(monthly_bounds(record["by_false_delta"]),truth)
        self.assertEqual(forward(rows,delays,2,2,1000)[0],truth)

    def test_no_extra_false_constraint(self):
        row = lambda delta,counts: {"minimum":{"correct_delta":delta,"counts":counts},
                                    "maximum":{"correct_delta":delta,"counts":counts}}
        record = {"by_false_delta":{"-1":row(-3,[5,1,2,0]),"1":row(2,[1,0,3,1])}}
        combined = campaign({"A":record,"B":record})
        self.assertEqual(monthly_bounds(combined),{-2:(-6,-6),0:(-1,-1),2:(4,4)})
        self.assertEqual(no_extra_false(combined),{"daily":-1,"shared":1})
