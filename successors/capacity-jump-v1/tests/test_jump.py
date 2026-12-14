from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import classify, point_certificate, support_bounds
from source import HERE, record, sources


class CapacityJumpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = record.load(HERE/'protocol.json')

    def test_mixing_gain_conserves_sensible_energy(self):
        before,after,zone,inlet,reference = map(Q,(3,5,20,21,-2))
        mixed = (before*zone+(after-before)*inlet)/after
        self.assertEqual(mixed-zone,(after-before)/after*(inlet-zone))
        self.assertEqual(after*(mixed-reference),before*(zone-reference)+(after-before)*(inlet-reference))

    def test_threshold_boundaries(self):
        interval = [Q(1,2),Q(2,3)]
        self.assertEqual(classify(Q(1,2),interval),'CERTIFIED')
        self.assertEqual(classify(Q(2,3),interval),'UNRESOLVED')
        self.assertEqual(classify(Q(3,4),interval),'REFUTED')

    def test_synthetic_finite_and_periodic_reserves(self):
        p = {'net_heat_error_kw':'1/1000'}
        plan = {'job_id':0,'C_kwh_K':'4','H_kw_K':'1/5','air_c':'0','heat_period_h':'1',
                'duty':'1/2','horizon_h':'48','target_c':'20','internal_gain_kw':'4',
                'hp_on_heat_kw':'0','amplitude_K':'0','initial_half_width_K':'1/10',
                'weather_period_h':'24','comfort_c':['19.5','20.5'],'side':'UPPER'}
        slack = Q(1,10**9)
        cases = ({'kind':'FINITE','hold_index':0,'time_h':'1/4'},
                 {'kind':'FINITE','hold_index':0,'time_h':'0'}, {'kind':'PERIODIC'})
        for support in cases:
            row = point_certificate(plan,{'support':support},p,slack)
            witness,bounds = support_bounds(plan,{'support':support},p,alternate=True)
            self.assertEqual(row['support'],witness)
            lo,hi = row['pre_jump_reserve_K']
            self.assertLessEqual(lo,bounds[0])
            self.assertGreaterEqual(hi,bounds[1])
            if witness['kind']=='FIRST_PERIOD':
                self.assertGreater(lo,Q(2,5))
                self.assertLess(hi,Q(41,100))
            elif witness['kind']=='INITIAL_LIMIT':
                self.assertLessEqual(lo,Q(2,5))
                self.assertGreaterEqual(hi,Q(2,5))
            else:
                self.assertLessEqual(lo,Q(99,200))
                self.assertGreaterEqual(hi,Q(99,200))

    def test_complete_source_and_target_bindings(self):
        _,parent,jobs,_ = sources(self.protocol)
        self.assertEqual(len(parent['roles']),5832)
        self.assertEqual(len(jobs),342)
        target = self.protocol['target']
        self.assertIn(target['critical_job_id'],parent['roles'][target['role_id']]['critical_job_ids'])

    def test_modified_parent_pin_is_refused(self):
        pins = self.protocol['source_files_sha256'].copy()
        pins[next(iter(pins))] = '0'*64
        with self.assertRaisesRegex(ValueError,'accepted capacity-exchange source'):
            sources({**self.protocol,'source_files_sha256':pins})
