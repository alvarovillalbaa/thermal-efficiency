from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import record
import study


class VariationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = record.load(record.HERE/'protocol.json')

    def test_same_rate_for_joint_scaling(self):
        box = {'capacitance_interval_kwh_K':['99/20','101/20'],
               'conductance_interval_kw_K':['99/500','101/500']}
        self.assertEqual(study.box_parameters(box),(Q(1,25),'both'))

    def test_degenerate_boxes(self):
        for c,h,label in [(['2','2'],['1','1'],'neither'),(['2','2'],['1','2'],'conductance_only'),
                          (['2','3'],['1','1'],'capacitance_only')]:
            self.assertEqual(study.box_parameters({'capacitance_interval_kwh_K':c,
                                                   'conductance_interval_kw_K':h}),(Q(1,2),label))

    def test_unordered_or_nonpositive_bounds_refused(self):
        for c in [['3','2'],['0','2'],['-1','1']]:
            with self.subTest(c=c), self.assertRaisesRegex(ValueError,'closed parameter interval'):
                study.box_parameters({'capacitance_interval_kwh_K':c,'conductance_interval_kw_K':['1','2']})

    def test_closed_temperature_boundary(self):
        card = {'comfort_c':['1','2'],'target_c':'3/2'}
        case = {'air_c':'1/2','amplitude_K':'1/2','initial_half_width_K':'1/2'}
        self.assertEqual(study.admit_case(case,card),1)
        for key,val in [('amplitude_K','51/100'),('initial_half_width_K','-1/2'),('initial_half_width_K','3/4')]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,'closed initial band'):
                study.admit_case({**case,key:val},card)

    def test_exact_authored_witnesses(self):
        config = self.protocol['control']
        proof = study.authored_witness(config)
        self.assertEqual(proof,audit.control(config))
        self.assertEqual(proof['smoothing_error_upper_K'],Q(1,50))
        self.assertGreater(proof['step_strict_lower_excess_K'],Q(1,10))
        self.assertGreater(proof['smooth_strict_lower_excess_K'],Q(1,12))

    def test_oversized_smoothing_refused(self):
        config = {**self.protocol['control'],'smoothing_duration_h':'1/4'}
        with self.assertRaisesRegex(ValueError,'strict variable-capacitance failures'):
            study.authored_witness(config)

    def test_incompatible_reference_state_refused(self):
        config = {**self.protocol['control'],'initial_c':'3/4'}
        with self.assertRaisesRegex(ValueError,'reference cycle'):
            study.authored_witness(config)

    def test_current_parent_admission(self):
        corner,source,card = record.parents()
        self.assertEqual((len(source['cases']),len(corner['roles'])),(324,5832))
        self.assertEqual(len(corner['jobs']),114)
        self.assertEqual(tuple(map(Q,card['comfort_c'])),(Q(39,2),Q(41,2)))
