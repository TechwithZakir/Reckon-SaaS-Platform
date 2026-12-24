frappe.ui.form.on("SaaS Invoice", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("View Invoice"), () => window.location.assign("/invoice/" + frm.doc.access_key));
		if (frm.doc.invoice_type === "Custom Service" && frm.doc.status === "Unpaid") {
			frm.add_custom_button(__("Mark as Paid"), () =>
				frappe.confirm(__("Has the payment of {0} arrived? The customer gets a receipt.", [format_currency(frm.doc.amount, frm.doc.currency)]), () =>
					frappe
						.call({ method: "reckon_saas_platform.custom_services.mark_service_paid", type: "POST", args: { name: frm.doc.name }, freeze: true })
						.then(() => frm.reload_doc())
				)
			);
		}
		frm.add_custom_button(__("Send Again"), () =>
			frappe
				.call({ method: "reckon_saas_platform.invoices.resend", args: { name: frm.doc.name }, freeze: true })
				.then((r) => {
					const m = r.message || {};
					frappe.show_alert({
						message: __("Email: {0}, SMS: {1}", [m.email ? __("sent") : __("not sent"), m.sms ? __("sent") : __("not sent")]),
						indicator: m.email || m.sms ? "green" : "orange",
					});
					frm.reload_doc();
				})
		);
		frappe.call({ method: "reckon_saas_platform.invoices.whatsapp_link", args: { name: frm.doc.name } }).then((r) => {
			if (r.message) frm.add_custom_button(__("Send on WhatsApp"), () => window.location.assign(r.message));
		});
	},
});
