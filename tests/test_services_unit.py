"""Implementation and training packages (no database)."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from frappe_stub import platform_modules  # noqa: E402


class ServiceTests(unittest.TestCase):
    def setUp(self):
        with platform_modules("services") as (_frappe, (services,)):
            self.s = services

    def test_default_list_has_the_four_packages(self):
        opts = self.s.parse(self.s.DEFAULT_TEXT)
        self.assertEqual([o["amount"] for o in opts], [10000, 20000, 50000, 100000])
        self.assertEqual([o["usd"] for o in opts], [83, 167, 417, 833])
        self.assertEqual(opts[0]["label"], "Training and support (5 days)")

    def test_bad_lines_and_commas_are_handled(self):
        opts = self.s.parse("Setup = 1,500\nnonsense\nFree = 0\n= 5\nBig = 2500.50")
        self.assertEqual(opts, [{"label": "Setup", "amount": 1500.0, "usd": None}, {"label": "Big", "amount": 2500.5, "usd": None}])

    def test_packages_go_with_taka_plans_only(self):
        opts = self.s.parse("Setup = 1000\nPack = 2000 | 20")
        self.assertEqual([self.s.amount_in(o, "USD") for o in opts], [0.0, 0.0])  # dollar plans are paid by card, which cannot sell services
        self.assertEqual([self.s.amount_in(o, "BDT") for o in opts], [1000.0, 2000.0])
        self.assertEqual(self.s.amount_in(opts[0], "EUR"), 0.0)


if __name__ == "__main__":
    unittest.main()
