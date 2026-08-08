frappe.listview_settings["Leave Policy Assignment"] = {
	onload(listview) {
		listview.page.add_inner_button(__("Bulk Leave Policy Assignment"), () => {
			frappe.set_route("Form", "Leave Control Panel");
		});

		const allowedRoles = ["HR Manager", "System Manager"];
		if (!allowedRoles.some((role) => frappe.user_roles.includes(role))) {
			return;
		}

		listview.page.add_inner_button(__("Preview Anniversary Renewals"), () => {
			frappe.call({
				method: "law_management.hr.leave_policy_assignment.preview_joining_date_leave_renewals",
				freeze: true,
				freeze_message: __("Checking joining-date leave assignments..."),
				callback(r) {
					if (r.message) {
						showRenewalPreview(r.message);
					}
				},
			});
		});
	},
};

function showRenewalPreview(report) {
	const escape = (value) => frappe.utils.escape_html(String(value || ""));
	const dueRows = report.due
		.map(
			(row) =>
				`<li>${escape(row.employee)}: ${escape(row.effective_from)} ${__("to")} ${escape(
					row.effective_to,
				)} (${__("work year")} ${escape(row.work_year)})</li>`,
		)
		.join("");
	const blockedRows = report.blocked
		.map((row) => `<li>${escape(row.employee)}: ${escape(row.reason)}</li>`)
		.join("");

	frappe.msgprint({
		title: __("Anniversary Renewal Preview"),
		indicator: report.blocked.length ? "orange" : "green",
		message: `
			<p><strong>${__("As of")}:</strong> ${escape(report.as_of_date)}</p>
			<p>${__("Due for automatic renewal")}: <strong>${report.due.length}</strong></p>
			${dueRows ? `<ul>${dueRows}</ul>` : ""}
			<p>${__("Already covered")}: <strong>${report.covered.length}</strong></p>
			<p>${__("Requires HR review")}: <strong>${report.blocked.length}</strong></p>
			${blockedRows ? `<ul>${blockedRows}</ul>` : ""}
		`,
	});
}
