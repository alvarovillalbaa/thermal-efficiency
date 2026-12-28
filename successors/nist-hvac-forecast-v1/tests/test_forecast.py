from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from regression import fit, prediction
from run import classify


def samples(slope):
    return [({'external_gradient_K':Q(g),'power_kW':Q(power)}, Q(3)+slope*g+5*power)
            for g in (-2,2) for power in (0,1)]


class ForecastTests(unittest.TestCase):
    def test_exact_interior_fit(self):
        points = samples(Q(1,2))
        result = fit(points,['external_gradient_K','power_kW'])
        self.assertEqual(result,{'intercept_K':3,'coefficients':{'external_gradient_K':Q(1,2),'power_kW':5}})
        self.assertEqual([prediction(result,x) for x,_ in points],[y for _,y in points])

    def test_constraint_refits_the_remaining_coefficients(self):
        points = [({'external_gradient_K':g,'power_kW':power}, Q(3)+2*g+5*power)
                  for g in (1,3) for power in (0,1)]
        result = fit(points,['external_gradient_K','power_kW'])
        self.assertEqual(result,{'intercept_K':5,'coefficients':{'external_gradient_K':1,'power_kW':5}})

    def test_later_hvac_changes_only_the_scoring_regime(self):
        parent = {'indoor_screen_degC':[10,40],'outdoor_screen_degC':[-40,55],'low_power_limit_W':200}
        protocol = {'air_screen_degC':[-40,130],'power_normalization_W_per_kW':1000}
        head = {'indoor':(0,'', [Q(20)]),'outdoor':(0,'',[Q(10)]),
                'hvac':(0,'',[Q(40),Q(120),Q(20),Q(30)])}
        two_ends = [{'indoor':(1,'',[Q(23)]),'hvac':(1,'',[Q(50),Q(w),None,None])} for w in (100,1000)]
        [(r1,x),(r2,y)] = [classify(head,end,0,protocol,parent) for end in two_ends]
        self.assertEqual((r1,r2),('low_to_low','low_to_high'))
        self.assertEqual(x,y)
        self.assertEqual(x,({'external_gradient_K':-10,'power_kW':Q(4,25),'supply_minus_return_K':10},3))
