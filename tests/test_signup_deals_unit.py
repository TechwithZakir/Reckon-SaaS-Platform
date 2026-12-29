"""A submitted signup is a New lead; its first verified payment converts the lead and makes one won deal."""

import json
import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

from frappe_stub import REPO_ROOT, _Dict, platform_modules

PKG = REPO_ROOT / "reckon_saas_platform"
SELLER = "Reckon Technologies Ltd."


class Record(_Dict):
    """A document kept in the fake site's store."""

    def __init__(self, site, values):
        super().__init__(values)
        self.__dict__["site"] = site

    def _write(self):
        self.site.rows[(self.doctype, self.name)] = dict(self)
        return self

    def insert(self, **_kw):
        if self.doctype in self.site.broken:
            raise RuntimeError(f"{self.doctype} cannot be saved")
        if not self.get("name"):
            self["name"] = self.get("source_name") or self.get("organization_name") or f"{self.doctype}-{len(self.site.rows) + 1}"
        return self._write()

    def save(self, **_kw):
        return self._write()

    def set(self, field, value):
        self[field] = value

    def db_set(self, field, value, update_modified=True):
        self[field] = value
        self._write()

    def add_tag(self, tag):
        self.site.tags.append((self.name, tag))

    def add_comment(self, _kind, text):
        self.site.comments.append((self.name, text))


class Site:
    def __init__(self, frappe, *rows):
        self.rows, self.tags, self.comments, self.broken, self.conversions = {}, [], [], set(), []
        for name, kind in (("New", "Open"), ("Contacted", "Ongoing"), ("Converted", "Won"), ("Junk", "Lost")):
            self.add("CRM Lead Status", name, type=kind)
        self.add("CRM Deal Status", "Won", type="Won")
        self.add("Company", SELLER, abbr="RTL")
        self.add("SaaS Plan", "Trial Plan", trial_days=14)
        self.add("SaaS Plan", "No Trial Plan", trial_days=0)
        for row in rows:
            self.add(**row)
        frappe.get_doc = self.get_doc
        frappe.get_all = lambda doctype, filters=None, pluck=None, **kw: [r[pluck] if pluck else _Dict(r) for r in self.find(doctype, filters or {})]
        frappe.db.get_value = self.get_value
        frappe.db.exists = lambda doctype, name=None: doctype == "DocType" or bool(self.find(doctype, name if isinstance(name, dict) else {"name": name}))
        frappe.get_meta = lambda doctype: _Dict(has_field=lambda field: True)
        frappe.clear_document_cache = Mock()
        frappe.get_attr = lambda path: self.convert_to_deal

    def add(self, doctype, name, **values):
        self.rows[(doctype, name)] = {"doctype": doctype, "name": name, **values}

    def find(self, doctype, filters):
        def ok(row):
            for field, want in filters.items():
                have = row.get(field)
                if isinstance(want, list):
                    if not {"is": bool(have) == (want[1] == "set"), ">": (have or 0) > want[1] if want[0] == ">" else False}[want[0]]:
                        return False
                elif have != want:
                    return False
            return True

        return [r for (dt, _n), r in list(self.rows.items()) if dt == doctype and ok(r)]

    def get_value(self, doctype, key, fields="name", as_dict=False, **_kw):
        found = self.find(doctype, key if isinstance(key, dict) else {"name": key})
        if not found:
            return None
        return _Dict({f: found[0].get(f) for f in fields}) if as_dict else found[0].get(fields)

    def get_doc(self, first, name=None, **_kw):
        return Record(self, first) if isinstance(first, dict) else Record(self, self.rows[(first, name)])

    def convert_to_deal(self, lead, deal, existing_contact, existing_organization):
        """Like the CRM: the lead ends as Qualified, a lost one is refused."""
        if self.rows[("CRM Lead", lead)]["status"] == "Junk":
            raise RuntimeError("Cannot convert a lead with status Junk")
        self.conversions.append(lead)
        self.rows[("CRM Lead", lead)].update(status="Qualified", converted=1)
        name = f"DEAL-{len(self.conversions)}"
        self.add("CRM Deal", name, lead=lead, contact=existing_contact, organization=existing_organization, **deal)
        return name

    def all(self, doctype):
        return self.find(doctype, {})


@contextmanager
def site(*rows, **settings):
    with platform_modules("signup_leads") as (frappe, (leads,)):
        frappe.settings.update(crm_leads_enabled=1, crm_leads_company=SELLER, crm_lead_source="", **settings)
        fake = Site(frappe, *rows)
        with patch.object(leads, "_phone", side_effect=lambda v: "+" + str(v).lstrip("+") if v and str(v) != "+" else ""):
            yield frappe, leads, fake


def signup(fake, name="REG-1", **values):
    fake.add("SaaS Registration", name, **{
        "business_name": "Globex Trading", "owner_name": "Buyer", "owner_email": "buyer@example.com", "owner_phone": "8801700000001",
        "plan": "Trial Plan", "saas_module": "reckonerp", "start_mode": "Free Trial", "company": "Globex Trading", **values})
    return fake.get_doc("SaaS Registration", name)


def pay(fake, name="PAY-1", amount=5000, status="Verified", company="Globex Trading", registration="REG-1"):
    fake.add("SaaS Subscription", f"SUB-{registration}", registration=registration)
    fake.add("SaaS Payment", name, status=status, amount=amount, currency="BDT", subscription=f"SUB-{registration}", company=company)
    return name


class SignupLeadTests(unittest.TestCase):
    def test_a_trial_signup_is_a_new_tagged_lead_from_web_signup(self):
        with site() as (_f, leads, fake):
            leads.record_signup(signup(fake))
            (lead,) = fake.all("CRM Lead")
            self.assertEqual((lead["status"], lead["source"], lead["company"], lead["organization"]), ("New", "Web Signup", SELLER, "Globex Trading"))
            self.assertEqual(fake.tags, [(lead["name"], "Trial subscription")])
            self.assertEqual(fake.rows[("SaaS Registration", "REG-1")]["crm_lead"], lead["name"])
            self.assertEqual(fake.all("CRM Deal"), [])

    def test_a_signup_without_a_trial_is_a_new_lead_tagged_pay_now(self):
        for values in ({"start_mode": "Pay Now"}, {"plan": "No Trial Plan"}):
            with site() as (_f, leads, fake):
                leads.record_signup(signup(fake, **values))
                (lead,) = fake.all("CRM Lead")
                self.assertEqual((lead["status"], lead["source"]), ("New", "Web Signup"))
                self.assertEqual(fake.tags, [(lead["name"], "Pay Now subscription")])

    def test_the_lead_of_the_unfinished_signup_is_reused(self):
        cases = (("New", "ReckonERP Signup (not completed)", "New", "Web Signup"), ("Contacted", "Facebook", "Contacted", "Facebook"),
                 ("Junk", None, "New", "Web Signup"), ("Converted", None, "New", "Web Signup"))
        for status, source, status_after, source_after in cases:
            old = {"doctype": "CRM Lead", "name": "L-1", "company": SELLER, "email": "buyer@example.com", "status": status, "source": source}
            with site(old) as (_f, leads, fake):
                leads.record_signup(signup(fake))
                (lead,) = fake.all("CRM Lead")
                self.assertEqual((lead["name"], lead["status"], lead["source"]), ("L-1", status_after, source_after))

    def test_another_companys_lead_or_source_is_never_used(self):
        other = {"doctype": "CRM Lead", "name": "L-X", "company": "Tenant", "email": "buyer@example.com", "status": "New"}
        taken = {"doctype": "CRM Lead Source", "name": "Web Signup", "source_name": "Web Signup", "rsa_company": "Tenant"}
        with site(other, taken) as (_f, leads, fake):
            leads.record_signup(signup(fake))
            mine = [lead for lead in fake.all("CRM Lead") if lead["company"] == SELLER]
            self.assertEqual([lead["source"] for lead in mine], ["Web Signup - RTL"])
            self.assertNotIn("organization", fake.rows[("CRM Lead", "L-X")])

    def test_a_crm_problem_never_stops_a_signup_and_leaves_nothing_behind(self):
        with site() as (frappe, leads, fake):
            fake.broken.add("CRM Lead")
            leads.record_signup(signup(fake))
            frappe.db.rollback.assert_called_once_with(save_point="signup_lead")
            frappe.log_error.assert_called_once()

    def test_nothing_happens_when_the_setting_is_off(self):
        with site() as (frappe, leads, fake):
            frappe.settings["crm_leads_enabled"] = 0
            leads.record_signup(signup(fake))
            leads.convert_paid_signup(pay(fake))
            self.assertEqual((fake.all("CRM Lead"), fake.all("CRM Deal")), ([], []))


class PaidDealTests(unittest.TestCase):
    def test_the_first_payment_converts_the_lead_into_one_won_deal(self):
        with site() as (frappe, leads, fake):
            frappe.utils.nowdate = lambda: "2026-12-29"
            leads.record_signup(signup(fake))
            leads.convert_paid_signup(pay(fake))
            leads.convert_paid_signup("PAY-1")  # the same event again
            leads.convert_paid_signup(pay(fake, "PAY-2"))  # next month's renewal
            (lead,), (deal,) = fake.all("CRM Lead"), fake.all("CRM Deal")
            self.assertEqual((lead["status"], lead["converted"]), ("Converted", 1))
            self.assertEqual((deal["status"], deal["deal_value"], deal["expected_deal_value"], deal["currency"], deal["company"]), ("Won", 5000, 5000, "BDT", SELLER))
            self.assertEqual(deal["expected_closure_date"], "2026-12-29")
            self.assertEqual(fake.rows[("SaaS Registration", "REG-1")]["crm_deal"], deal["name"])

    def test_a_deal_uses_the_sellers_own_contact_and_organization(self):
        theirs = ({"doctype": "Contact", "name": "Tenant contact", "rsa_company": "Globex Trading"},
                  {"doctype": "Contact Email", "name": "e1", "email_id": "buyer@example.com", "parenttype": "Contact", "parent": "Tenant contact"},
                  {"doctype": "CRM Organization", "name": "Globex Trading", "organization_name": "Globex Trading", "company": "Tenant"})
        with site(*theirs) as (_f, leads, fake):
            leads.record_signup(signup(fake))
            leads.convert_paid_signup(pay(fake))
            (deal,) = fake.all("CRM Deal")
            self.assertEqual(fake.rows[("Contact", deal["contact"])]["rsa_company"], SELLER)
            self.assertEqual(fake.rows[("CRM Organization", deal["organization"])]["company"], SELLER)

    def test_a_lost_lead_that_pays_is_converted(self):
        with site() as (_f, leads, fake):
            leads.record_signup(signup(fake))
            next(iter(fake.find("CRM Lead", {})))["status"] = "Junk"
            leads.convert_paid_signup(pay(fake))
            self.assertEqual(fake.all("CRM Lead")[0]["status"], "Converted")
            self.assertEqual(len(fake.all("CRM Deal")), 1)

    def test_a_deal_the_sales_team_already_made_is_won_not_doubled(self):
        with site() as (_f, leads, fake):
            leads.record_signup(signup(fake))
            fake.add("CRM Deal", "D-OWN", lead=fake.all("CRM Lead")[0]["name"], status="Negotiation")
            leads.convert_paid_signup(pay(fake))
            self.assertEqual([(d["name"], d["status"], d["deal_value"]) for d in fake.all("CRM Deal")], [("D-OWN", "Won", 5000)])

    def test_a_payment_for_a_module_added_later_counts_for_the_companys_signup(self):
        with site() as (_f, leads, fake):
            leads.record_signup(signup(fake))
            leads.convert_paid_signup(pay(fake, registration=None))
            self.assertEqual(len(fake.all("CRM Deal")), 1)

    def test_only_a_newly_verified_payment_with_an_amount_is_queued(self):
        with site() as (frappe, leads, _fake):
            def saved(changed=True, **values):
                leads.payment_saved(_Dict({"name": "PAY-1", "status": "Verified", "amount": 10, **values}, has_value_changed=lambda f: changed))
                return frappe.enqueue.call_count

            self.assertEqual(saved(status="Pending Verification"), 0)
            self.assertEqual(saved(amount=0), 0)
            self.assertEqual(saved(changed=False), 0)
            self.assertEqual(saved(), 1)
            self.assertTrue(frappe.enqueue.call_args.kwargs["enqueue_after_commit"])
            frappe.enqueue.side_effect = RuntimeError("queue is down")
            saved()  # the payment is still saved
            frappe.log_error.assert_called_once()

    def test_the_daily_run_retries_paid_signups_only(self):
        with site() as (_f, leads, fake):
            leads.record_signup(signup(fake))
            leads.convert_missed_signups()
            self.assertEqual(fake.all("CRM Deal"), [])
            pay(fake)
            leads.convert_missed_signups()
            self.assertEqual(len(fake.all("CRM Deal")), 1)


class WiringTests(unittest.TestCase):
    def test_hooks_and_fields(self):
        hooks = (PKG / "hooks.py").read_text(encoding="utf-8")
        for name in ("record_signup", "payment_saved", "convert_missed_signups"):
            self.assertIn(f"reckon_saas_platform.signup_leads.{name}", hooks)
        meta = json.loads((PKG / "saas_platform" / "doctype" / "saas_registration" / "saas_registration.json").read_text(encoding="utf-8"))
        self.assertTrue({"crm_lead", "crm_deal"} <= {f["fieldname"] for f in meta["fields"]} & set(meta["field_order"]))


if __name__ == "__main__":
    unittest.main()
