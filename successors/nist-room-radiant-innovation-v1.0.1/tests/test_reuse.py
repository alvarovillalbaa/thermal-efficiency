from datetime import datetime, timezone
from fractions import Fraction as Q
import unittest

from reuse import HOUR, cards, corrected, observations, scores, worst


class ReuseTests(unittest.TestCase):
    def test_only_requested_sensor_values_are_accessed_and_age_expires(self):
        start = datetime(2025,2,1,tzinfo=timezone.utc)
        a,b,c,d = [start + j*HOUR for j in range(4)]
        calls = []
        def measure(at):
            calls.append(at)
            return (80,None)
        data = list(observations([(a,b),(c,d)],{a,d},
                                 dict.fromkeys((a,b,c,d),((1,2),(3,4))),
                                 lambda t: ((70,40),(60,50)),measure,1))
        self.assertEqual(calls,[a,d])
        self.assertEqual(data[1][3],((1,10,20),None))
        self.assertEqual(data[2][3],(None,None))

    def test_decayed_clipped_and_gap_predictions(self):
        limits = (0,1000)
        self.assertEqual(corrected(100,100,(2,40,-10),("carry",Q(1,2),None),limits),110)
        self.assertEqual(corrected(100,100,(1,40,-10),("carry",Q(1,2),Q(12)),limits),112)
        self.assertEqual(corrected(100,100,(1,-40,-10),("carry",Q(1,2),Q(12)),limits),88)
        self.assertEqual(corrected(100,150,(2,40,-10),"copied_gap",limits),140)
        self.assertEqual(corrected(2,70,(1,-40,-10),("carry",Q(1,2),None),limits),0)

    def test_scheduled_forecast_keeps_existing_fallback(self):
        start = datetime(2025,2,1,tzinfo=timezone.utc)
        items = [(start,True,((1,2),(1,2)),(None,None),((5,10),(3,7)))]
        def inaccessible(*args):
            raise AssertionError("requested issue must reuse its existing forecast")
        outcome = scores(items,("carry",Q(1),None),inaccessible,(0,20),("test1","test2"))
        self.assertEqual(outcome["rooms"]["test1"]["MAE_K"],Q(3,1000000))
        self.assertEqual(outcome["rooms"]["test2"]["MAE_K"],Q(7,1000000))

    def test_registers_unmodified_control_before_strengths(self):
        selected=list(cards({"retentions_per_hour":["1/4","1"],
                             "maximum_applied_correction_K":["1/2",None]}))
        self.assertEqual(len(selected),5)
        self.assertEqual(selected[0],("driver",Q(0),None))
        self.assertEqual(selected[-1],("retention:1/cap:none",Q(1),None))

    def test_shared_metric_maxima_accept_one_pass_input(self):
        values = iter([{"room1":{"MAE_K":5,"p95_K":6}},{"room2":{"MAE_K":4,"p95_K":10}}])
        self.assertEqual(worst(values),{"MAE_K":5,"p95_K":10})


if __name__=="__main__":
    unittest.main()
