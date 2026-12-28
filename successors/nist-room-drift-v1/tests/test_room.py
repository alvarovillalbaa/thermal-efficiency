from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from independent import certify
from run import eligible, errors, fit, instant, number
sys.path.pop(0)


class RoomDrift(unittest.TestCase):
    def test_power_screen_and_origin_only_weather(self):
        protocol = {'indoor_screen_degC': [10,40], 'outdoor_screen_degC': [-40,55], 'low_power_limit_W': 200}
        left = {'indoor': (0, 'a', [Q(20)]), 'outdoor': (0, 'a', [Q(10)]), 'hvac': (0, 'a', [Q(100), Q(80)])}
        right = {'indoor': (1, 'b', [Q(19)]), 'outdoor': (1, 'b', [None]), 'hvac': (1, 'b', [Q(130), Q(70)])}
        self.assertEqual(eligible(left,right,0,protocol), ('eligible', (-10,-1)))
        right['hvac'][2][1] = Q(71)
        self.assertEqual(eligible(left,right,0,protocol), ('above_low_power_limit', None))
        right['hvac'][2][1] = Q(-1)
        self.assertEqual(eligible(left,right,0,protocol), ('negative_power', None))

    def test_bounded_fit_and_independent_certificate(self):
        inputs = [('a', Q(-5), Q(-9)), ('a', Q(4), Q(9))]
        card = fit(inputs)
        self.assertEqual(card['gradient_coefficient'], 1)
        certify(card, inputs)
        self.assertEqual(errors(card, inputs)['gradient']['MAE_K'], Q(9, 2))
        flat = [('a', Q(-3), Q(-1)), ('a', Q(-3), Q(1))]
        self.assertEqual(fit(flat)['gradient_coefficient'], 0)
        certify(fit(flat), flat)

    def test_clock_and_literal_missingness(self):
        self.assertEqual(instant('2014-03-09 01:00:00-05:00').hour, 6)
        self.assertEqual(instant('2014-03-09 03:00:00-04:00').hour, 7)
        with self.assertRaises(ValueError):
            instant('2014-01-01 00:00:00')
        self.assertIsNone(number('NaN'))
        self.assertEqual(number('-1.25E1'), Q(-25,2))
