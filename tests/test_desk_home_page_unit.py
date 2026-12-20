"""Signing in must reach a workspace, not bounce off the setup wizard forever.

``frappe/utils/install.py`` sets ``desktop:home_page`` to "setup-wizard" at install and
the wizard rewrites it to "workspace" when it finishes. A site whose wizard never
finished in the browser keeps the install value while ``is_setup_complete()`` turns
True, and the desk and the router then disagree: boot sends you to the wizard, the
router decides the wizard is over and sends you back, forever.
"""

from __future__ import annotations

import unittest

from frappe_stub import platform_modules


class DeskHomePageTests(unittest.TestCase):
    def repair(self, *, setup_complete: bool, current: str | None):
        """Run the repair against one site's state; returns what it wrote, or None."""
        with platform_modules("install") as (frappe, (install,)):
            frappe.is_setup_complete.return_value = setup_complete
            frappe.db.get_default.return_value = current
            frappe.db.set_default.reset_mock()
            install.ensure_desk_home_page()
            calls = frappe.db.set_default.call_args_list
        return calls[0][0] if calls else None

    def test_a_finished_site_still_pointing_at_the_wizard_is_sent_to_a_workspace(self):
        self.assertEqual(
            self.repair(setup_complete=True, current="setup-wizard"),
            ("desktop:home_page", "workspace"),
        )

    def test_a_site_mid_setup_still_reaches_its_wizard(self):
        """The loop needs both halves. Without setup_complete there is no loop to fix,
        and rewriting this would strand a real new site away from its own wizard."""
        self.assertIsNone(self.repair(setup_complete=False, current="setup-wizard"))

    def test_a_home_page_somebody_chose_is_left_alone(self):
        for current in ("workspace", "my-dashboard", None):
            with self.subTest(current=current):
                self.assertIsNone(self.repair(setup_complete=True, current=current))


if __name__ == "__main__":
    unittest.main()
