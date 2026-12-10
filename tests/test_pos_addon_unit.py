"""POS as a checkbox on the ReckonBooks plan (no database)."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from frappe_stub import platform_modules  # noqa: E402


class PosAddonTests(unittest.TestCase):
    def setUp(self):
        with platform_modules("pos_addon") as (_frappe, (pos,)):
            self.pos = pos

    def test_monthly_and_yearly_add_on_price(self):
        plan = {"pos_addon_price": 200, "yearly_months_charged": 10}
        self.assertEqual(self.pos.addon_price(plan, "Monthly"), 200)
        self.assertEqual(self.pos.addon_price(plan, "Yearly"), 2000)
        self.assertEqual(self.pos.addon_price({**plan, "pos_addon_yearly_price": 1800}, "Yearly"), 1800)

    def test_only_a_plan_with_the_box_and_a_price_offers_pos(self):
        self.assertTrue(self.pos.offered({"allow_pos_addon": 1, "pos_addon_price": 2}))
        self.assertFalse(self.pos.offered({"allow_pos_addon": 0, "pos_addon_price": 2}))
        self.assertFalse(self.pos.offered({"allow_pos_addon": 1, "pos_addon_price": 0}))
        self.assertFalse(self.pos.offered(None))

    def test_covered_modules_gain_and_lose_pos_without_touching_others(self):
        self.assertEqual(self.pos.covered_with(None, True), "pos")
        self.assertEqual(self.pos.covered_with("hrms\npos", True), "hrms\npos")
        self.assertEqual(self.pos.covered_with("hrms\npos", False), "hrms")
        self.assertIsNone(self.pos.covered_with("pos", False))


if __name__ == "__main__":
    unittest.main()
