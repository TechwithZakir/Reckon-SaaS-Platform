frappe.ui.form.on("SaaS Subscription", {
	refresh(frm) {
		if (frm.is_new() || ["Expired", "Cancelled"].includes(frm.doc.status)) return;
		frm.add_custom_button(__("Send Custom Service"), () =>
			frappe
				.call({ method: "reckon_saas_platform.custom_services.service_options", args: { subscription: frm.doc.name } })
				.then((r) => r.message && send_custom_service(frm, r.message))
		);
	},
});

function send_custom_service(frm, options) {
	const dialog = new frappe.ui.Dialog({
		title: __("Send Custom Service"),
		fields: [
			{
				fieldname: "package",
				fieldtype: "Select",
				label: __("Start from a package (optional)"),
				options: [""].concat(options.packages.map((p) => p.label)).join("\n"),
				hidden: options.packages.length ? 0 : 1,
				onchange() {
					const picked = options.packages.find((p) => p.label === dialog.get_value("package"));
					if (picked) dialog.set_values({ label: picked.label, amount: picked.amount });
				},
			},
			{ fieldname: "label", fieldtype: "Data", label: __("Service"), reqd: 1, length: 140 },
			{ fieldname: "details", fieldtype: "Small Text", label: __("What is included") },
			{
				fieldname: "amount",
				fieldtype: "Float",
				precision: 2,
				label: __("Amount ({0})", [options.currency]),
				reqd: 1,
				description: options.currency === "BDT" ? __("Before VAT. VAT is added on the invoice.") : "",
			},
			{ fieldname: "due_date", fieldtype: "Date", label: __("Due Date"), reqd: 1, default: options.due_date },
		],
		primary_action_label: __("Send to Customer"),
		primary_action(values) {
			frappe
				.call({
					method: "reckon_saas_platform.custom_services.send_custom_service",
					args: {
						subscription: frm.doc.name,
						label: values.label,
						details: values.details,
						amount: values.amount,
						due_date: values.due_date,
					},
					freeze: true,
				})
				.then((r) => {
					if (!r.message) return;
					dialog.hide();
					frappe.msgprint({
						title: __("Service sent"),
						indicator: "green",
						message: __("Invoice {0} for {1} is on the customer's Subscription page.", [
							`<a href="/app/saas-invoice/${encodeURIComponent(r.message.invoice)}">${frappe.utils.escape_html(r.message.invoice)}</a>`,
							frappe.utils.escape_html(r.message.amount),
						]) +
							(options.currency === "BDT"
								? ""
								: "<br><br>" +
								  __("Next: send a Payoneer payment request for {0} to {1}, or email your bank details for a wire transfer. Write the invoice number on it.", [
										frappe.utils.escape_html(r.message.amount),
										frappe.utils.escape_html(r.message.email || __("the customer")),
								  ])),
					});
				});
		},
	});
	dialog.show();
}
