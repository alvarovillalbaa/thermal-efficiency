"""T2 authored calendars,representation boxes and boundary arithmetic controls."""
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import primary
import record
def review(): return {'reported_gap_dates':{'Y1:Aug':['2013-08-0'+str(i) for i in range(2,7)],'Y2:Oct':['2015-10-'+str(i) for i in [20,21,22]],'Y2:Jan':['2016-01-26']}}
def card(n,lo,hi): return {'nominal_kWh':Q(n),'box_kWh':[Q(lo),Q(hi)]}
class Parity(unittest.TestCase):
    def test_non_gap_factor(self): self.assertEqual(primary.calendar_card('Y1','Jul',review())['modeled_proration_factor'],1)
    def test_five_day_august_factor(self): self.assertEqual(primary.calendar_card('Y1','Aug',review())['modeled_proration_factor'],Q(31,26))
    def test_three_day_october_factor(self): self.assertEqual(primary.calendar_card('Y2','Oct',review())['modeled_proration_factor'],Q(31,28))
    def test_one_day_january_factor(self): self.assertEqual(primary.calendar_card('Y2','Jan',review())['modeled_proration_factor'],Q(31,30))
    def test_year2_display_order_is_not_chronology(self):
        self.assertEqual(primary.calendar_card('Y2','Feb',review())['calendar_year'],2015)
        self.assertEqual(primary.calendar_card('Y2','Jan',review())['calendar_year'],2016)
    def test_duplicate_gap_dates_rejected(self):
        r=review(); r['reported_gap_dates']['Y1:Aug']*=2
        with self.assertRaises(ValueError): primary.calendar_card('Y1','Aug',r)
    def test_wrong_month_gap_date_rejected(self):
        r=review(); r['reported_gap_dates']['Y1:Aug']=['2013-09-02']
        with self.assertRaises(ValueError): primary.calendar_card('Y1','Aug',r)
    def test_zero_box_is_nonnegative(self): self.assertEqual(primary.box(Q(0)),[Q(0),Q(1,20)])
    def test_integer_and_rational_boxes_agree(self):
        for n in [0,1,10,999]: self.assertEqual(primary.box(Q(n,10)),audit.interval(n))
    def test_reported_day_model_can_close(self):
        f=Q(31,26); delta=primary.residual(primary.box(Q(31)),[v*f for v in primary.box(Q(26))])
        self.assertEqual(primary.disposition(delta),'BOXES_OVERLAP'); self.assertLess(delta[0],0); self.assertGreater(delta[1],0)
    def test_outside_box_remains_unreconciled(self):
        delta=primary.residual(primary.box(Q(8)),primary.box(Q(10)))
        self.assertEqual(delta,[Q(-21,10),Q(-19,10)]); self.assertEqual(primary.disposition(delta),'BOXES_DISJOINT')
    def test_closed_boundary_touch_is_not_rejected(self):
        delta=primary.residual(primary.box(Q(1)),primary.box(Q(9,10)))
        self.assertEqual(delta[0],0); self.assertEqual(primary.disposition(delta),'BOXES_OVERLAP')
    def test_factor_changes_comparison_not_source(self):
        value=Q(26); modeled=value*Q(31,26)
        self.assertEqual(value,26); self.assertEqual(modeled,31)
    def test_positive_relative_decrease(self):
        result=primary.contrast(card(100,99,101),card(80,79,81))
        self.assertEqual(result['nominal_relative_decrease'],Q(1,5)); self.assertEqual(result['nominal_decrease_kWh'],20)
    def test_exact_relative_interval(self):
        result=primary.contrast(card(100,99,101),card(80,79,81))
        self.assertEqual(result['relative_decrease_box'],[Q(18,99),Q(22,101)])
    def test_nonpositive_denominator_box_refused(self):
        with self.assertRaises(ValueError): primary.contrast(card(1,0,2),card(1,0,2))
    def test_common_unit_scaling_preserves_relative_change(self):
        a=primary.contrast(card(100,99,101),card(80,79,81)); b=primary.contrast(card(1000,990,1010),card(800,790,810))
        self.assertEqual(a['relative_decrease_box'],b['relative_decrease_box'])
    def test_zero_months_have_asymmetric_sum_box(self):
        months=[primary.box(Q(0)) for _ in range(12)]; self.assertEqual([sum(v[i] for v in months) for i in [0,1]],[0,Q(3,5)])
    def test_duplicate_json_key_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json'; p.write_text('{"x":0,"x":1}')
            with self.assertRaises(ValueError): record.load(p)
    def test_nonfinite_json_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json'; p.write_text('{"x":NaN}')
            with self.assertRaises(ValueError): record.load(p)
if __name__=='__main__': unittest.main()
