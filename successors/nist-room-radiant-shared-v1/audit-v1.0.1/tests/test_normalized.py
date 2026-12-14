import unittest

from audit_normalized import normalize


class ReaderTests(unittest.TestCase):
    def test_order_and_outcomes_are_preserved(self):
        original = {"room_order": ["living_room", "master_bedroom"], "scores": {"test": 1}}
        result = normalize(original)
        self.assertIsInstance(original["room_order"], list)
        self.assertEqual(result["room_order"], ("living_room", "master_bedroom"))
        self.assertIs(result["scores"], original["scores"])

    def test_refuses_untyped_room_order(self):
        for value in ("living_room", ["living_room", None]):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "ordered room labels"):
                normalize({"room_order": value})
