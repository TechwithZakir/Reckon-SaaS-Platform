"""A login holding module roles but no company assignment is placed in its company, and nothing wider."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from frappe_stub import platform_modules  # noqa: E402

CRM = {"key": "crm", "tenant_role_prefix": "Reckon CRM"}
HRMS = {"key": "hrms", "tenant_role_prefix": "Reckon HRMS", "tenant_default_role": "Employee Self Service",
        "tenant_role_map": {"HR Manager": "HR Manager", "Employee Self Service": "Employee Self Service"}}
CHOICES = {
    "crm": [{"label": "Manager", "role_profile": "Company Manager", "module_role": ""}],
    "hrms": [{"label": "HR Manager", "role_profile": "Company Manager", "module_role": "HR Manager"},
             {"label": "Employee Self Service", "role_profile": "Company Manager", "module_role": "Employee Self Service"}],
}


def choices_of(module):
    return CHOICES[module["key"]]


class UserAssignmentTests(unittest.TestCase):
    def setUp(self):
        with platform_modules("user_assignment") as (_frappe, (ua,)):
            self.ua = ua

    def test_a_base_role_names_the_modules_first_choice(self):
        choice = self.ua.choice_for_role(CRM, {"Reckon CRM User", "Sales User"}, CHOICES["crm"])
        self.assertEqual(choice["label"], "Manager")

    def test_employee_base_role_is_only_self_service(self):
        choice = self.ua.choice_for_role(HRMS, {"Reckon HRMS Employee"}, CHOICES["hrms"])
        self.assertEqual(choice["label"], "Employee Self Service")

    def test_a_shared_role_names_its_own_choice_not_the_first(self):
        choice = self.ua.choice_for_role(HRMS, {"Employee Self Service"}, CHOICES["hrms"])
        self.assertEqual(choice["label"], "Employee Self Service")
        self.assertEqual(self.ua.choice_for_role(HRMS, {"HR Manager"}, CHOICES["hrms"])["label"], "HR Manager")

    def test_no_module_role_means_no_access(self):
        self.assertIsNone(self.ua.choice_for_role(CRM, {"Sales User", "Employee"}, CHOICES["crm"]))

    def test_only_modules_the_company_holds_are_given(self):
        rows = self.ua.access_rows([CRM, HRMS], {"Reckon CRM User", "Reckon HRMS Employee"},
                                   lambda company, key: key == "crm", "Acme Ltd", choices_of)
        self.assertEqual([r["module"] for r in rows], ["crm"])

    def test_a_company_admin_places_only_their_own_company_and_staff_place_anyone(self):
        may = self.ua.may_place_in
        self.assertTrue(may("Acme", False, ["Acme"]))
        self.assertFalse(may("Beta", False, ["Acme"]))  # an admin cannot move a login into another company
        self.assertFalse(may("Acme", False, []))
        self.assertTrue(may("Beta", True, []))


if __name__ == "__main__":
    unittest.main()
