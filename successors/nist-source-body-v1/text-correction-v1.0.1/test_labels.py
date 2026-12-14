import unittest
import inventory


class LabelTests(unittest.TestCase):
    def test_COP_annotation_preserves_three_distinct_rows(self):
        text = 'Heating Mode Yr.1 1 2\nHeating Mode Yr. 1 3 4\nHeating Mode (-) Yr. 1 5 6\nHeating Mode (-) Yr. 2 7 8'
        self.assertEqual(inventory.matching_rows(text, 'Heating Mode', 'Y1'), [['1', '2'], ['3', '4'], ['5', '6']])

    def test_cooling_annotation(self):
        self.assertEqual(inventory.matching_rows('Cooling Mode (-) Yr. 2 0.00 4.14', 'Cooling Mode', 'Y2'), [['0.00', '4.14']])

    def test_wrong_mode_or_year_excluded(self):
        self.assertEqual(inventory.matching_rows('Heating Mode (-) Yr. 2 3\nCooling Mode Yr. 1 4', 'Heating Mode', 'Y1'), [])


if __name__ == '__main__':
    unittest.main()
