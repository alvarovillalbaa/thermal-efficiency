from collections import namedtuple
from datetime import datetime, timezone
from fractions import Fraction as Q
from unittest import TestCase

from memory import HOUR, MICRO, Window, admit, constraints, dot, encode_weights, forecast


class ThermalMemoryTests(TestCase):
    def test_warmup_resets_and_uses_only_prior_rooms(self):
        row = namedtuple("Pair", "issue start drivers target")
        t = datetime(2024, 1, 1, tzinfo=timezone.utc)
        rows = [row(t, (Q(10), Q(12)), (Q(8), Q(0), Q(0)), (Q(14), Q(12))),
                row(t+HOUR, (Q(14), Q(12)), (Q(8), Q(0), Q(0)), (Q(15), Q(12))),
                row(t+3*HOUR, (Q(35), Q(12)), (Q(8), Q(0), Q(0)), (Q(16), Q(12)))]
        output = list(admit(rows, Q(1, 2), 1))
        self.assertEqual(len(output), 1)
        self.assertEqual(output[0].history, (10*MICRO, 12*MICRO))

    def test_rollout_carries_slow_state_and_never_reads_target(self):
        row = Window(0, (12*MICRO, 14*MICRO), (0,0,0), (0,0), (8*MICRO, 10*MICRO))
        weights = (Q(0),Q(0),Q(0),Q(0),Q(1,2))*2
        card = {"memory":True,"exchange":False,"coefficients":weights}
        self.assertEqual(forecast(row,card,Q(1,2),1,encode_weights(weights)), (10*MICRO,12*MICRO))
        self.assertEqual(forecast(row,card,Q(1,2),2,encode_weights(weights)), (10*MICRO,12*MICRO))

    def test_cross_room_and_mass_weights_share_room_budget(self):
        row = (Q(0),Q(1,2),Q(0),Q(0),Q(1,4))*2 + (Q(1,4),)
        self.assertTrue(all(dot(coef,row)<=bound for _,coef,bound in constraints(True,True)))
        self.assertFalse(all(dot(coef,(*row[:-1],Q(1,2)))<=bound for _,coef,bound in constraints(True,True)))
