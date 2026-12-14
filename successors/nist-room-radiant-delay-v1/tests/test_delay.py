from datetime import datetime,timezone
from fractions import Fraction as Q
from types import SimpleNamespace
import unittest

from delay import HOUR, fit_gap, sensor_estimates, windows


class DelayTests(unittest.TestCase):
    def test_fit_constrains_floor_ceiling_and_degenerate_regressor(self):
        for pairs,slope,b in [([(0,10),(2,4)],0,7), ([(0,1),(2,7)],1,3),
                               ([(1,2),(1,8)],0,5), ([(0,3),(2,4)],Q(1,2),3)]:
            model = fit_gap(pairs)
            self.assertEqual((model["slope"],model["intercept_micro"]),(slope,b))

    def test_uses_the_aged_air_pair_and_even_rounding(self):
        estimates = sensor_estimates((21,25),(19,24),(20,27),
                    [{"slope":Q(1,2),"intercept_micro":0},{"slope":Q(1,2),"intercept_micro":0}])
        self.assertEqual(estimates,{"stale_radiant":(20,27),"stale_gap":(22,28),"adapted_gap":(21,27)})

    def test_requires_contiguous_air_and_old_radiant_but_no_future_radiant(self):
        t = datetime(2015,2,1,tzinfo=timezone.utc)
        tape = {t+i*HOUR:SimpleNamespace(issue=t+i*HOUR,target=i) for i in range(4)}
        sensor = {k:(tape[k],(20,20)) for k in (t,t+HOUR,t+2*HOUR)}
        included = list(windows(tape,sensor,[1,2],2,[2]))
        self.assertEqual([(r.issue,end) for r,_,_,end in included],[(t+2*HOUR,3)])
        del tape[t+HOUR]
        self.assertEqual(list(windows(tape,sensor,[1,2],2,[2])),[])


if __name__=="__main__":
    unittest.main()
