// Vendor admins (Administrator, System Manager, Reckon Vendor Superuser) see every company's records, so each
// list that has a Company field gets a Company filter beside the standard filters. Tenant users never see it:
// their lists are already limited to their own company.
(function () {
	const COMPANY_FIELDS = ["company", "rd_company", "rsa_company", "reckon_company"];

	function is_vendor_admin() {
		if (frappe.boot && frappe.boot.reckon_tenant_company) return false;
		if (frappe.session && frappe.session.user === "Administrator") return true;
		return frappe.user && frappe.user.has_role && frappe.user.has_role(["System Manager", "Reckon Vendor Superuser"]);
	}

	function company_field(meta) {
		const links = (meta && meta.fields ? meta.fields : []).filter(
			(df) => df.fieldtype === "Link" && df.options === "Company"
		);
		for (const name of COMPANY_FIELDS) {
			const df = links.find((field) => field.fieldname === name);
			if (df) return df;
		}
		return links[0];
	}

	function add_company_filter(list) {
		if (!list || list.view_name !== "List" || !is_vendor_admin()) return;
		const df = company_field(list.meta);
		if (!df || df.in_standard_filter) return;
		if (!frappe.perm.has_perm(list.doctype, df.permlevel || 0)) return;
		const config = {
			fieldtype: "Link",
			options: "Company",
			fieldname: df.fieldname,
			label: __("Company"),
			condition: "=",
			is_filter: 1,
		};
		const current = list.custom_filter_configs || (list.settings && list.settings.custom_filter_configs);
		if (typeof current === "function") {
			list.custom_filter_configs = () =>
				Promise.resolve(current()).then((configs) => (configs || []).filter((c) => c.fieldname !== df.fieldname).concat([config]));
		} else {
			list.custom_filter_configs = (current || []).filter((c) => c.fieldname !== df.fieldname).concat([config]);
		}
	}

	function patch() {
		const base = frappe.views && frappe.views.BaseList;
		if (!base || base.prototype.__reckon_company_filter) return false;
		const original = base.prototype.setup_filter_area;
		base.prototype.setup_filter_area = function () {
			try {
				add_company_filter(this);
			} catch (e) {
				console.warn("Company filter not added", e);
			}
			return original.apply(this, arguments);
		};
		base.prototype.__reckon_company_filter = true;
		return true;
	}

	if (!patch()) $(document).on("startup", patch);
})();
