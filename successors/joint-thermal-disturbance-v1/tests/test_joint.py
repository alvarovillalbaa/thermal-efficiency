from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from check_radius import check_job
from radius import bracket, evaluation_period, ratio
from study import classify


class JointThermalTests(unittest.TestCase):
    def test_period_needs_literal_untruncated_tape(self):
        self.assertEqual(evaluation_period(Q(48),Q(1,10),Q(24),Q(0)),Q(1,10))
        self.assertEqual(evaluation_period(Q(48),Q(1,10),Q(24),Q(1)),Q(24))
        self.assertEqual(evaluation_period(Q(48),Q(5,2),Q(24),Q(0)),Q(48))
        self.assertEqual(evaluation_period(Q(48),Q(16),Q(24),Q(1)),Q(48))

    def test_ratio_and_decision_boundary_are_directed(self):
        self.assertEqual(ratio((-1,2),(Q(1,4),Q(1,2))),(-4,8))
        report = classify((Q(1),Q(2)),[Q(1),Q(2),Q(3)])
        self.assertEqual(report,['CERTIFIED','UNRESOLVED','REFUTED'])

    def test_constant_plant_with_exact_one_kw_radius(self):
        plan = {
            'side':'LOWER','C_kwh_K':'24','H_kw_K':'1','air_c':'0','amplitude_K':'0',
            'initial_half_width_K':'1/4','heat_period_h':'1/10','duty':'1/2',
            'target_c':'20','comfort_c':['19','21'],'internal_gain_kw':'20','hp_on_heat_kw':'0',
            'horizon_h':'48','weather_period_h':'24'}
        p = {'radius_width_target_kw':'1/2000','outward_audit_slack_kw':'1/100000000',
             'maximum_cover_depth':12,'maximum_cover_leaves_per_job':128}
        for side in ('LOWER','UPPER'):
            plan['side'] = side
            result = bracket(plan,p)
            lo,hi = result['radius_interval_kw']
            self.assertTrue(lo<=1<=hi and hi-lo<Q(1,2000))
            self.assertEqual(result['evaluation_period_h'],Q(1,10))
            check_job(result,plan,p)
