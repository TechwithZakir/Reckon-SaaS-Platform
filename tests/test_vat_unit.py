"""VAT on Taka subscriptions (no database)."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from frappe_stub import platform_modules  # noqa: E402


class VatTests(unittest.TestCase):
    def setUp(self):
        with platform_modules("vat") as (_frappe, (vat,)):
            self.vat = vat

    def test_taka_plans_get_five_percent_by_default(self):
        self.assertEqual(self.vat.with_vat(200, "BDT"), (200.0, 10.0, 210.0))
        self.assertEqual(self.vat.with_vat(2000, "bdt"), (2000.0, 100.0, 2100.0))

    def test_other_currencies_carry_no_vat_here(self):
        self.assertEqual(self.vat.with_vat(2, "USD"), (2.0, 0.0, 2.0))
        self.assertEqual(self.vat.vat_rate(None), 0.0)

    def test_the_settings_rate_wins_and_bad_values_fall_back(self):
        self.assertEqual(self.vat.vat_rate("BDT", 7.5), 7.5)
        self.assertEqual(self.vat.vat_rate("BDT", "x"), 5.0)
        self.assertEqual(self.vat.vat_rate("BDT", 0), 0.0)

    def test_amounts_are_rounded_to_the_paisa(self):
        self.assertEqual(self.vat.with_vat(333.33, "BDT"), (333.33, 16.67, 350.0))

    def test_a_discounted_price_is_taxed_after_the_discount(self):
        self.assertEqual(self.vat.with_vat(200 - 50, "BDT"), (150.0, 7.5, 157.5))


if __name__ == "__main__":
    unittest.main()
