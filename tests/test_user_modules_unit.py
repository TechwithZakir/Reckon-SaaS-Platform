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


if __name__ == "__main__":
    unittest.main()
