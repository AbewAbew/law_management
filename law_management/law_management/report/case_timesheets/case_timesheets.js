// Copyright (c) 2026, Tbest and contributors
// For license information, please see license.txt

frappe.query_reports["Case Timesheets"] = {
    filters: [
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            default: frappe.datetime.month_start()
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            default: frappe.datetime.month_end()
        },
        {
            fieldname: "case",
            label: __("Reference No."),
            fieldtype: "Link",
            options: "Case"
        },
        {
            fieldname: "reference_type",
            label: __("Reference Type"),
            fieldtype: "Select",
            options: "\nEL\nELR"
        },
        {
            fieldname: "user",
            label: __("User"),
            fieldtype: "Link",
            options: "User"
        }
    ],

    onload(report) {
        report.page.add_inner_button(__("Export PDF"), () => {
            const params = new URLSearchParams({
                filters: JSON.stringify(report.get_filter_values())
            });
            window.open(`/api/method/law_management.timesheet_export.download_timesheet_report_pdf?${params.toString()}`);
        });
    }
};
