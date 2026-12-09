"""A person has only the modules they were given, even in a company that holds every module."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from frappe_stub import platform_modules  # noqa: E402


class NarrowTests(unittest.TestCase):
    def setUp(self):
        with platform_modules("user_modules") as (_frappe, (um,)):
            self.um = um

    def test_given_modules_narrow_the_company_list_in_order(self):
        self.assertEqual(self.um.narrow(["accounts", "crm", "hrms", "distribution"], {"hrms", "crm"}), ["crm", "hrms"])

    def test_none_means_every_module(self):
        self.assertEqual(self.um.narrow(["crm", "hrms"], None), ["crm", "hrms"])

    def test_a_module_not_given_is_not_kept_even_when_the_company_holds_it(self):
        self.assertEqual(self.um.narrow(["distribution"], {"crm"}), [])


class FollowerTests(unittest.TestCase):
    def test_an_addon_follows_the_module_it_belongs_to(self):
        with platform_modules("user_modules") as (_frappe, (um,)):
            with_followers = um.with_followers
        follows = {"pos": "accounts"}
        self.assertEqual(with_followers({"accounts"}, follows), {"accounts", "pos"})
        self.assertEqual(with_followers({"crm"}, follows), {"crm"})
        self.assertEqual(with_followers({"accounts", "pos"}, follows), {"accounts", "pos"})


class LandingTests(unittest.TestCase):
    def setUp(self):
        with platform_modules("user_modules") as (_frappe, (um,)):
            self.um = um

    def test_a_person_without_the_default_module_lands_in_their_first_module(self):
        order = ["distribution", "accounts", "crm", "hrms"]
        self.assertEqual(self.um.landing_module(["hrms", "crm"], order, "distribution"), "crm")

    def test_the_default_module_wins_when_the_person_has_it_and_nothing_is_forced_otherwise(self):
        order = ["distribution", "accounts", "crm"]
        self.assertIsNone(self.um.landing_module(["crm", "distribution"], order, "distribution"))
        self.assertIsNone(self.um.landing_module([], order, "distribution"))


if __name__ == "__main__":
    unittest.main()
