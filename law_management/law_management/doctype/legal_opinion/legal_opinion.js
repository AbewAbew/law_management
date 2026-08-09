frappe.ui.form.on("Legal Opinion", {
	setup(frm) {
		frm.set_query("author", () => ({
			query: "law_management.law_management.doctype.legal_opinion.legal_opinion.get_eligible_users",
			filters: { purpose: "author", practice_area: frm.doc.practice_area },
		}));
		frm.set_query("reviewer", () => ({
			query: "law_management.law_management.doctype.legal_opinion.legal_opinion.get_eligible_users",
			filters: { purpose: "reviewer", practice_area: frm.doc.practice_area },
		}));
		frm.set_query("user", "permitted_users", () => ({
			query: "law_management.law_management.doctype.legal_opinion.legal_opinion.get_eligible_users",
			filters: { purpose: "reader" },
		}));
	},

	refresh(frm) {
		set_status_indicator(frm);
		if (["Approved", "Superseded", "Archived"].includes(frm.doc.status)) {
			frm.disable_form();
		}
		set_workflow_controls(frm);
	},

	practice_area(frm) {
		frm.set_value("author", "");
		frm.set_value("reviewer", "");
	},
});

function set_status_indicator(frm) {
	const colors = {
		Draft: "gray",
		"Under Review": "orange",
		"Returned for Revision": "red",
		Approved: "green",
		Superseded: "blue",
		Archived: "gray",
	};
	frm.page.set_indicator(frm.doc.status, colors[frm.doc.status] || "gray");
}

function set_workflow_controls(frm) {
	if (frm.is_new()) return;

	if (["Draft", "Returned for Revision"].includes(frm.doc.status)) {
		frm.add_custom_button(__("Submit for Review"), () => run_transition(frm, "submit_for_review"));
	}
	if (frm.doc.status === "Under Review") {
		frm.add_custom_button(__("Approve"), () => run_transition(frm, "approve"), __("Review"));
		frm.add_custom_button(__("Return for Revision"), () => {
			frappe.prompt(
				{
					fieldname: "reason",
					fieldtype: "Small Text",
					label: __("Reason"),
					reqd: 1,
				},
				(values) => run_transition(frm, "return_for_revision", { reason: values.reason }),
				__("Return for Revision")
			);
		}, __("Review"));
	}
	if (frm.doc.status === "Approved") {
		frm.add_custom_button(__("Archive"), () => run_transition(frm, "archive"));
	}
}

function run_transition(frm, method, args = {}) {
	frm.call(method, args).then(() => frm.reload_doc());
}
