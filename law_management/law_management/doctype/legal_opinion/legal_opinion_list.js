frappe.listview_settings["Legal Opinion"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {
			Draft: "gray",
			"Under Review": "orange",
			"Returned for Revision": "red",
			Approved: "green",
			Superseded: "blue",
			Archived: "gray",
		};
		return [__(doc.status), colors[doc.status] || "gray", `status,=,${doc.status}`];
	},
};
