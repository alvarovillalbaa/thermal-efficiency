"""T2 analytic positive-part, crossing, occupancy and state-carry controls."""

import sys
import unittest
from decimal import Context, Decimal as D
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import comfort as c
import reference as ref
DATA_TIER = 'T2'
CTX = Context(prec=80)


class T2ContinuousComfort(unittest.TestCase):
    def contains(self, bound, expected):
        self.assertLessEqual(bound[0], expected); self.assertGreaterEqual(bound[1],expected)

    def run_case(self, start=20, outdoor=20, lower=19.5, upper=20.5, occupied=True):
        return c.interval(c.point(start),1,1,outdoor,0,0,0,1,lower,upper,occupied)

    def test_tier(self): self.assertEqual(DATA_TIER,'T2')

    def test_exponential_encloses_independent(self):
        for x in (F(0),F(1,100),F(1,4),F(1),F(10),F(64)):
            expected=CTX.exp(CTX.divide(D(-x.numerator),D(x.denominator)))
            self.contains(c.decay(x),expected)

    def test_exponential_refuses_domain(self):
        for x in (-1,65):
            with self.assertRaises(ValueError):c.decay(x)

    def test_stationary_inside(self):
        r=self.run_case();self.assertEqual(r['comfort_Kh'],c.ZERO);self.assertEqual(r['violation_h'],c.ZERO)

    def test_stationary_outside(self):
        r=self.run_case(18,18);self.contains(r['comfort_Kh'],D('1.5'));self.contains(r['violation_h'],D(1))

    def test_boundary_is_zero_measure(self):
        r=self.run_case(19.5,19.5);self.assertEqual(r['comfort_Kh'],c.ZERO);self.assertEqual(r['violation_h'],c.ZERO)

    def test_unoccupied_still_propagates(self):
        r=self.run_case(18,20,occupied=False)
        self.assertEqual(r['comfort_Kh'],c.ZERO);self.assertGreater(r['end'][0],18)

    def test_lower_crossing_analytic(self):
        r=self.run_case(18,20)
        # T=20-2 exp(-t), crossing lower19.5 at ln4 > horizon: all low.
        expected=CTX.subtract(CTX.multiply(D(2),CTX.subtract(D(1),CTX.exp(D(-1)))),D('.5'))
        self.contains(r['comfort_Kh'],expected);self.contains(r['violation_h'],D(1))

    def test_recovery_crosses_before_endpoint(self):
        r=self.run_case(18,21)
        crossing=CTX.ln(D(2))
        expected=CTX.subtract(D('1.5'),CTX.multiply(D('1.5'),crossing))
        self.contains(r['comfort_Kh'],expected);self.contains(r['violation_h'],crossing)
        self.assertGreater(r['end'][0],D('19.5'));self.assertGreater(r['comfort_Kh'][0],0)

    def test_hot_crossing_symmetry(self):
        a=self.run_case(18,22);b=self.run_case(22,18)
        self.contains(c.sub(a['comfort_Kh'],b['comfort_Kh']),D(0))

    def test_both_sides_can_be_violated(self):
        r=self.run_case(18,26)
        self.assertGreater(r['comfort_Kh'][0],0);self.assertGreater(r['maximum_deviation_K'][0],D('2.5'))

    def test_carried_state_matches_single_interval(self):
        first=c.interval(c.point(18),1,1,22,0,0,0,F(1,2),19.5,20.5)
        second=c.interval(first['end'],1,1,22,0,0,0,F(1,2),19.5,20.5)
        whole=self.run_case(18,22)
        self.contains(c.sub(c.add(first['comfort_Kh'],second['comfort_Kh']),whole['comfort_Kh']),D(0))
        self.contains(c.sub(second['end'],whole['end']),D(0))

    def test_no_reset_after_ambient_jump(self):
        first=self.run_case(18,20);second=c.interval(first['end'],1,1,22,0,0,0,1,19.5,20.5)
        self.assertLess(second['end'][1],self.run_case(22,22)['end'][0])

    def test_initial_enclosure_preserved(self):
        r=c.interval((D(18),D(19)),1,1,22,0,0,0,1,19.5,20.5)
        self.assertLessEqual(r['end'][0],self.run_case(18,22)['end'][0])
        self.assertGreaterEqual(r['end'][1],self.run_case(19,22)['end'][1])

    def test_invalid_domain(self):
        for args in ((0,1,1,19,20),(1,0,1,19,20),(1,1,0,19,20),(1,1,1,20,19)):
            C,H,h,lo,hi=args
            with self.assertRaises(ValueError):c.interval(c.point(20),C,H,20,0,0,0,h,lo,hi)

    def test_nonfinite_state_refused(self):
        with self.assertRaises(ValueError):c.point(float('nan'))

    def test_independent_analytic_reference(self):
        for start,outdoor in ((18,18),(18,21),(18,26),(22,18),(20,20)):
            primary=self.run_case(start,outdoor)
            other=ref.interval(D(start),1,1,outdoor,0,0,0,1,19.5,20.5)
            for key in ('end','comfort_Kh','violation_h','maximum_deviation_K','thermal_change_kWh','zone_input_kWh','envelope_exchange_kWh'):
                self.contains(primary[key],other[key])

    def test_signed_environmental_ledger(self):
        r=self.run_case(18,21)
        self.assertGreater(r['envelope_exchange_kWh'][0],0)
        self.contains(r['balance_residual_kWh'],D(0))

    def test_peak_is_not_only_last_endpoint(self):
        r=self.run_case(18,21)
        self.contains(r['maximum_deviation_K'],D('1.5'))
        self.assertGreater(r['end'][0],D('19.5'))


if __name__=='__main__':unittest.main()
