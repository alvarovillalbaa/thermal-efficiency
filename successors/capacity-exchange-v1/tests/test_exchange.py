from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from exchange_source import HERE, matrix, record, reopen
from margins import margin_bracket, periodic_upper, verify_margin, verify_periodic
from run import check_cycles, cycle_fixture, mix


class ExchangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = record.load(HERE/'protocol.json')

    def test_capacity_jump_conserves_sensible_energy(self):
        old,new,zone,inlet = Q(2),Q(3),Q(20),Q(22)
        Tref = Q(-7)
        after = mix(old,new,zone,inlet)
        self.assertEqual(after-zone,Q(2,3))
        self.assertEqual(new*(after-Tref),old*(zone-Tref)+(new-old)*(inlet-Tref))
        self.assertEqual(mix(old,new,zone,zone),zone)

    def test_exact_cycle_checks_sharp_limit(self):
        self.assertEqual(check_cycles(cycle_fixture(self.protocol),self.protocol),4)

    def test_signed_initial_and_heat_margins(self):
        p = self.protocol
        plan = {'job_id':0,'C_kwh_K':'4','H_kw_K':'1/5','air_c':'0','heat_period_h':'1',
                'duty':'1/2','horizon_h':'48','target_c':'20','internal_gain_kw':'4',
                'hp_on_heat_kw':'0','amplitude_K':'0','initial_half_width_K':'1/10',
                'weather_period_h':'24','comfort_c':['19.5','20.5'],'side':'UPPER',
                'parent_radius_lower_kw':'1/100'}
        bound = margin_bracket(plan,p)
        self.assertLessEqual(bound['margin_interval_K'][0],Q(2,5))
        self.assertGreaterEqual(bound['margin_interval_K'][1],Q(2,5))
        verify_margin(bound,plan,p)
        period = periodic_upper(plan,p)
        verify_periodic(period,plan,p)
        self.assertLessEqual(period['margin_interval_K'][0],Q(99,200))
        self.assertGreaterEqual(period['margin_interval_K'][1],Q(99,200))

    def test_complete_readback_of_frozen_thermal_roles(self):
        finite,periodic,roles = matrix(self.protocol,reopen(self.protocol))
        self.assertEqual(len(roles),5832)
        self.assertEqual(sum(r['class']=='FINITE_EXCHANGE_GAIN' for r in roles),171)
        self.assertEqual(sum(r['class']=='NO_CAPACITY_EXCHANGE' for r in roles),130)
        self.assertTrue(finite and periodic)
