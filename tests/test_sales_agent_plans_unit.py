"""The one-time update that puts the five agents on the Sales Agent plans."""

from __future__ import annotations

import unittest
from unittest.mock import Mock

from frappe_stub import _Dict, platform_modules

OLD = ["Lead discovery campaigns", "Human approval, or Autopilot within your limits", "CRM sync", "Our own row", "Free trial"]


class Db:
    def __init__(self, rows, commerce=1):
        self.rows, self.plan, self.commerce = rows, _Dict(name="Sales Agent Basic", covered_modules=None), commerce

    def get_value(self, *_a, **_k):
        return self.commerce

    def set_value(self, doctype, name, field, value, **_k):
        if doctype == "SaaS Plan":
            self.plan[field] = value
        else:
            next(r for r in self.rows if r.name == name)[field] = value

    def delete(self, _doctype, filters):
        self.rows[:] = [r for r in self.rows if r.name != filters["name"]]


class SalesAgentPlanPatchTests(unittest.TestCase):
    def run_patch(self, times=1, commerce=1):
        with platform_modules("patches.sales_agent_plans_five_agents", "marketing") as (frappe, (patch, marketing)):
            rows = [_Dict(name=f"r{i}", feature=f, idx=i, value="15 days" if f == "Free trial" else "") for i, f in enumerate(OLD, 1)]
            db = frappe.db = Db(rows, commerce)
            frappe.get_all = lambda dt, **_k: [_Dict(db.plan)] if dt == "SaaS Plan" else sorted(db.rows, key=lambda r: r.idx)
            frappe.get_doc = lambda d: _Dict(insert=lambda **_k: db.rows.append(_Dict(d, name=f"n{len(db.rows)}-{d['idx']}")))
            frappe.clear_cache = Mock()
            for _ in range(times):
                patch.execute()
            bn = marketing.marketing_bn.BN
            return db, sorted(db.rows, key=lambda r: r.idx), patch, bn

    def test_agents_come_first_and_rows_the_vendor_keeps_stay(self):
        db, rows, patch, bn = self.run_patch()
        names = [r.feature for r in rows]
        self.assertEqual([n.split(":")[0] for n in names[:5]], ["Sales Agent", "Conversations Agent", "Content and Media Agent", "Commerce Agent", "Campaign Agent"])
        self.assertEqual(names[8:], ["Human approval, or Autopilot within your limits", "Our own row", "Free trial"])
        self.assertEqual(rows[-1].value, "15 days")
        self.assertEqual([r.idx for r in rows], list(range(1, len(rows) + 1)))
        self.assertEqual(db.plan.covered_modules, "commerce_agent")
        for text in patch.agent_rows(True):
            self.assertIn(text, bn)

    def test_running_it_twice_changes_nothing_more(self):
        once, twice = self.run_patch()[1], self.run_patch(times=2)[1]
        self.assertEqual([(r.feature, r.idx) for r in once], [(r.feature, r.idx) for r in twice])

    def test_a_site_without_the_commerce_agent_does_not_promise_it(self):
        db, rows, *_ = self.run_patch(commerce=0)
        self.assertIsNone(db.plan.covered_modules)
        self.assertFalse(any(r.feature.startswith("Commerce Agent") for r in rows))

    def test_modules_a_plan_already_covers_are_kept(self):
        with platform_modules("patches.sales_agent_plans_five_agents") as (_f, (patch,)):
            self.assertEqual(patch.with_module("crm, hrms", "commerce_agent"), "crm\nhrms\ncommerce_agent")
            self.assertEqual(patch.with_module("commerce_agent", "commerce_agent"), "commerce_agent")
