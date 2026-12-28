"""T2 exact diagnostic controls independent of ambient Decimal context."""

import sys
import unittest
from decimal import Decimal as D,localcontext
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import study
DATA_TIER='T2'


class T2GapControls(unittest.TestCase):
    def test_positive_box_under_hostile_context(self):
        lo=D('5.2428266006414022778884402220277144407887039E-15');hi=D('5.2428266006414022778884402220277144407887040E-15')
        for precision in (6,28,80):
            with localcontext() as ctx:
                ctx.prec=precision
                self.assertEqual(study.absolute_box((lo,hi)),(lo,hi))

    def test_negative_box(self):
        self.assertEqual(study.absolute_box((D('-3.00000000000000000000000000001'),D('-2'))),
                         (D(2),D('3.00000000000000000000000000001')))

    def test_zero_crossing_box(self):
        self.assertEqual(study.absolute_box((D(-2),D(3))),(D(0),D(3)))

    def test_unordered_refused(self):
        with self.assertRaises(ValueError):study.absolute_box((D(2),D(1)))


if __name__=='__main__':unittest.main()
