// Copyright (c) 2025, Tbest and contributors
// For license information, please see license.txt

const STANDARD_BILLING_RATES_USD = {
    "Partner": 250,
    "Senior Associate": 230,
    "Associate": 200,
    "Junior Associate": 150
};
const CASE_INVOICE_ROLES = ["HR Manager", "Legal Finance", "Legal Partner", "System Manager"];
const CASE_TEAM_MANAGEMENT_ROLES = ["Legal Partner", "System Manager"];
// Finance and HR may add people to a Case team (not remove or edit them).
const CASE_TEAM_ADD_ROLES = ["Legal Finance", "HR Manager"];
// Roles that may create a Case but only read it once saved (mirrors case.py).
const CASE_CREATE_ONLY_ROLES = ["Legal Finance"];

frappe.ui.form.on("Case", {
    setup(frm) {
        frm.set_query("currency", function () {
            return {
                filters: {
                    enabled: 1
                }
            };
        });

        frm.set_query("case_lead", function () {
            return {
                query: "law_management.law_management.doctype.case.case.get_lawyer_users"
            };
        });
    },

    onload(frm) {
        if (frm.is_new() && !frm.doc.currency) {
            frm.set_value("currency", "USD");
        }

        sync_case_child_currencies(frm);
    },

    refresh(frm) {
        sync_case_child_currencies(frm);
        setup_activity_type_autocomplete(frm);

        const can_approve_fixed_fee = frappe.user_roles.some(role => ["Legal Partner", "System Manager"].includes(role));
        frm.set_df_property("fixed_fee_ready_to_bill", "read_only", can_approve_fixed_fee ? 0 : 1);
        frm.set_df_property("success_fee_condition_met", "read_only", can_approve_fixed_fee ? 0 : 1);
        frm.set_df_property("contingency_outcome_confirmed", "read_only", can_approve_fixed_fee ? 0 : 1);

        // Show button for Fixed Fee (Milestones OR Upfront/Completion)
        // Billing logic removed as per new Legal Bill workflow

        // Filter "Assign To" Sidebar to only show Case Members
        // Logic moved to global patch below

        // Filter Team Members to only show Legal Team
        frm.set_query("user", "team_members", function () {
            return {
                query: "law_management.law_management.doctype.case.case.get_legal_team_users"
            };
        });

        configure_team_member_permissions(frm);
        lock_case_for_create_only_users(frm);
        const can_edit_case = frm.has_perm("write") && !is_case_create_only_user();

        if (can_edit_case && can_manage_case_team()) {
            setup_team_member_grid_buttons(frm);
        } else if (can_only_add_case_team()) {
            setup_add_team_member_button(frm);
        }

        // Make Time Log User field Read-only
        frm.fields_dict['time_logs'].grid.update_docfield_property('user', 'read_only', 1);

        // Retainer Schedule Generation Button
        if ((frm.is_new() || can_edit_case) && frm.doc.billing_type === "Retainer") {
            frm.fields_dict['generate_retainer_schedule_btn'].$wrapper.find('button').off("click").on('click', () => {
                frm.call({
                    method: "generate_retainer_schedule",
                    doc: frm.doc,
                    callback: function (r) {
                        if (!r.exc && r.message) {
                            frm.set_value("retainer_schedules", r.message);

                            // Determine End Date from the last row if exists
                            if (r.message.length > 0) {
                                let last_row = r.message[r.message.length - 1];
                                frm.set_value("payment_end_date", last_row.end_date);
                            }

                            frappe.msgprint(__("Retainer Schedule Generated"));
                        }
                    }
                });
            });
        }


        // Create Invoice Button
        frm.add_custom_button(__('Create Invoice'), function () {
            if (frm.is_dirty()) {
                frappe.msgprint(__("Please save the Case before creating an invoice so the latest time logs and retainer usage are included."));
                return;
            }

            if (frm.doc.billing_type === "Retainer") {
                // Retainer Invoice Logic
                if (!frm.doc.retainer_schedules || frm.doc.retainer_schedules.length === 0) {
                    frappe.msgprint(__("Please Generate Retainer Schedule first."));
                    return;
                }

                let invoiceable_schedules = frm.doc.retainer_schedules.filter(d => !d.legal_bill);
                if (invoiceable_schedules.length === 0) {
                    frappe.msgprint(__("All retainer periods already have Legal Bills."));
                    return;
                }

                let options = invoiceable_schedules.map(d => {
                    return {
                        label: `${d.schedule_name} (${d.start_date} - ${d.end_date}) : ${format_currency(d.amount, frm.doc.currency || "USD")}`,
                        value: d.schedule_name
                    }
                });

                let d = new frappe.ui.Dialog({
                    title: 'Create Retainer Invoice',
                    fields: [
                        {
                            label: 'Select Period',
                            fieldname: 'schedule_name',
                            fieldtype: 'Select',
                            options: options,
                            reqd: 1
                        }
                    ],
                    primary_action_label: 'Create',
                    primary_action(values) {
                        frm.call({
                            method: "law_management.law_management.doctype.case.case.create_retainer_invoice",
                            args: {
                                case_name: frm.doc.name,
                                schedule_name: values.schedule_name
                            },
                            freeze: true,
                            callback: function (r) {
                                if (!r.exc && r.message) {
                                    d.hide();
                                    frappe.set_route("Form", "Legal Bill", r.message);
                                }
                            }
                        });
                    }
                });
                d.show();

            } else if (frm.doc.billing_type === "Hourly") {
                open_hourly_invoice_dialog(frm);

            } else if (is_fixed_fee_billing_type(frm) && frm.doc.payment_structure === "Milestones") {
                // Milestone Invoice Logic
                if (!frm.doc.milestones || frm.doc.milestones.length === 0) {
                    frappe.msgprint(__("No Milestones defined."));
                    return;
                }

                let invoiceable_milestones = frm.doc.milestones.filter(m => m.status === 'Ready to Bill' && !m.legal_bill);
                if (invoiceable_milestones.length === 0) {
                    frappe.msgprint(__("No milestones are Ready to Bill."));
                    return;
                }

                let options = invoiceable_milestones.map(m => {
                    return {
                        label: `${m.milestone_name} : ${format_currency(m.amount, frm.doc.currency || "USD")}`,
                        value: m.milestone_name
                    }
                });

                let d = new frappe.ui.Dialog({
                    title: 'Create Milestone Invoice',
                    fields: [
                        {
                            label: 'Select Milestone',
                            fieldname: 'milestone_name',
                            fieldtype: 'Select',
                            options: options,
                            reqd: 1
                        }
                    ],
                    primary_action_label: 'Create',
                    primary_action(values) {
                        frm.call({
                            method: "law_management.law_management.doctype.case.case.create_milestone_invoice",
                            args: {
                                case_name: frm.doc.name,
                                milestone_name: values.milestone_name
                            },
                            freeze: true,
                            callback: function (r) {
                                if (!r.exc && r.message) {
                                    d.hide();
                                    frappe.set_route("Form", "Legal Bill", r.message);
                                }
                            }
                        });
                    }
                });
                d.show();

            } else if (is_fixed_fee_billing_type(frm)) {
                if (!frm.doc.fixed_fee_ready_to_bill) {
                    frappe.msgprint(__("A Legal Partner must mark the Fixed Fee Ready to Bill before invoicing."));
                    return;
                }
                if (frm.doc.fixed_fee_legal_bill) {
                    frappe.set_route("Form", "Legal Bill", frm.doc.fixed_fee_legal_bill);
                    return;
                }

                frappe.call({
                    method: "law_management.law_management.doctype.case.case.create_fixed_fee_invoice",
                    args: {
                        case_name: frm.doc.name
                    },
                    freeze: true,
                    callback: function (r) {
                        if (!r.exc && r.message) {
                            frappe.set_route("Form", "Legal Bill", r.message);
                        }
                    }
                });

            } else if (frm.doc.billing_type === "Contingency") {
                if (!frm.doc.contingency_outcome_confirmed) {
                    frappe.msgprint(__("A Legal Partner must confirm the recovery outcome before invoicing."));
                    return;
                }
                if (frm.doc.contingency_legal_bill) {
                    frappe.set_route("Form", "Legal Bill", frm.doc.contingency_legal_bill);
                    return;
                }

                frappe.call({
                    method: "law_management.law_management.doctype.case.case.create_contingency_invoice",
                    args: {
                        case_name: frm.doc.name
                    },
                    freeze: true,
                    callback(r) {
                        if (!r.exc && r.message) {
                            frappe.set_route("Form", "Legal Bill", r.message);
                        }
                    }
                });

            } else {
                // Manual invoice fallback for billing types without a generated path.
                frappe.new_doc('Legal Bill', {
                    case_reference: frm.doc.name,
                    customer: frm.doc.client,
                    currency: frm.doc.currency || "USD"
                });
            }
        });

        if (frm.is_new() || !can_create_case_invoice()) {
            frm.remove_custom_button(__('Create Invoice'));
        }

        setup_success_fee_invoice_button(frm);

        // Add "Export Timesheets" button (PDF or CSV, dates as "01 December 2026")
        if (!frm.is_new() && frm.doc.time_logs && frm.doc.time_logs.length > 0) {
            frm.add_custom_button(__('Export Timesheets'), function () {
                show_export_timesheets_dialog(frm);
            });
        }
    },

    success_fee_base(frm) {
        update_success_fee_amount(frm);
    },

    success_fee_percentage(frm) {
        update_success_fee_amount(frm);
    },

    has_success_fee(frm) {
        update_success_fee_amount(frm);
    },

    percentage_of_recovery(frm) {
        update_contingency_breakdown(frm);
    },

    settlement_amount(frm) {
        update_contingency_breakdown(frm);
    },

    approved_contingency_expenses(frm) {
        update_contingency_breakdown(frm);
    },

    expense_handling(frm) {
        update_contingency_breakdown(frm);
    },

    currency(frm) {
        sync_case_child_currencies(frm);
    },
});

frappe.ui.form.on('Case Time Log', {
    time_logs_add: function (frm, cdt, cdn) {
        if (!is_case_team_member(frm, frappe.session.user)) {
            remove_time_log_row(frm, cdt, cdn);
            frappe.msgprint(__("Only case team members can log time on this case."));
            return;
        }

        // Auto-fill User with current session user
        frappe.model.set_value(cdt, cdn, 'user', frappe.session.user);
    }
});

frappe.ui.form.on('Case Member', {
    user: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (row.user) {
            frappe.model.set_value(cdt, cdn, 'currency', 'USD');
            frappe.call({
                method: "law_management.law_management.doctype.case.case.get_user_role_mapping",
                args: { user: row.user },
                callback: function (r) {
                    if (r.message) {
                        frappe.model.set_value(cdt, cdn, 'role', r.message);
                    }
                }
            });
        }
    },

    role: function (frm, cdt, cdn) {
        set_standard_billing_rate(cdt, cdn);
    }
});

function set_standard_billing_rate(cdt, cdn) {
    let row = locals[cdt][cdn];
    frappe.model.set_value(cdt, cdn, 'currency', 'USD');
    let rate = STANDARD_BILLING_RATES_USD[row.role];

    if (rate) {
        frappe.model.set_value(cdt, cdn, 'billing_rate', rate);
    }
}

function setup_activity_type_autocomplete(frm) {
    const grid = frm.fields_dict.time_logs && frm.fields_dict.time_logs.grid;
    if (!grid) {
        return;
    }

    grid.update_docfield_property("activity_type", "ignore_validation", 1);

    frappe.call({
        method: "law_management.law_management.doctype.case.case.get_activity_type_options",
        callback(r) {
            grid.update_docfield_property("activity_type", "options", r.message || []);
        }
    });
}

function is_fixed_fee_billing_type(frm) {
    return ["Fixed Fee", "Flat Fee"].includes(frm.doc.billing_type);
}

function can_create_case_invoice() {
    return CASE_INVOICE_ROLES.some(role => frappe.user_roles.includes(role));
}

function can_manage_case_team() {
    return frappe.session.user === "Administrator"
        || CASE_TEAM_MANAGEMENT_ROLES.some(role => frappe.user_roles.includes(role));
}

function show_export_timesheets_dialog(frm) {
    const fields = [
        {
            label: __('Format'),
            fieldname: 'file_format',
            fieldtype: 'Select',
            options: [
                { label: 'PDF', value: 'pdf' },
                { label: 'CSV (Excel)', value: 'csv' }
            ],
            default: 'pdf',
            reqd: 1
        }
    ];

    const schedules = frm.doc.billing_type === "Retainer" ? (frm.doc.retainer_schedules || []) : [];
    if (schedules.length) {
        const options = [{ label: __("All Periods"), value: "All" }];
        schedules.forEach(row => {
            options.push({
                label: `${row.schedule_name} (${frappe.datetime.str_to_user(row.start_date)} - ${frappe.datetime.str_to_user(row.end_date)})`,
                value: row.schedule_name
            });
        });
        fields.push({
            label: __('Select Period'),
            fieldname: 'schedule_name',
            fieldtype: 'Select',
            options: options,
            default: "All",
            reqd: 1
        });
    }

    const dialog = new frappe.ui.Dialog({
        title: __('Export Timesheets'),
        fields: fields,
        primary_action_label: __('Export'),
        primary_action(values) {
            dialog.hide();
            const params = new URLSearchParams({
                case: frm.doc.name,
                file_format: values.file_format,
                schedule_name: values.schedule_name || "All"
            });
            window.open(`/api/method/law_management.timesheet_export.download_case_timesheets?${params.toString()}`);
        }
    });
    dialog.show();
}

function is_case_create_only_user() {
    if (frappe.session.user === "Administrator") {
        return false;
    }
    const roles = frappe.user_roles;
    const has_edit_role = ["Legal Partner", "System Manager", "Legal Associate", "Legal Paralegal"]
        .some(role => roles.includes(role));
    return !has_edit_role && CASE_CREATE_ONLY_ROLES.some(role => roles.includes(role));
}

function lock_case_for_create_only_users(frm) {
    // Finance can fill in a new Case, but saved Cases are read-only for them.
    if (frm.is_new() || !is_case_create_only_user()) {
        return;
    }
    frm.disable_form();
    frm.set_intro(__("This Case is read-only for Finance. You can still add team members. Ask a Legal Partner for other changes."), "blue");
}

function configure_team_member_permissions(frm) {
    const can_manage = can_manage_case_team();
    const team_grid = frm.fields_dict.team_members && frm.fields_dict.team_members.grid;

    frm.set_df_property("team_members", "read_only", can_manage ? 0 : 1);
    if (!team_grid) {
        return;
    }

    team_grid.cannot_add_rows = !can_manage;
    team_grid.cannot_delete_rows = !can_manage;
    frm.refresh_field("team_members");
}

function update_success_fee_amount(frm) {
    const amount = frm.doc.has_success_fee
        ? flt(frm.doc.success_fee_base) * flt(frm.doc.success_fee_percentage) / 100
        : 0;
    frm.set_value("success_fee_amount", flt(amount, 2));
}

function setup_success_fee_invoice_button(frm) {
    if (frm.is_new() || !can_create_case_invoice() || !frm.doc.has_success_fee) {
        return;
    }

    if (frm.doc.success_fee_legal_bill) {
        frm.add_custom_button(__("Open Success Fee Invoice"), () => {
            frappe.set_route("Form", "Legal Bill", frm.doc.success_fee_legal_bill);
        }, __("Billing"));
        return;
    }

    if (!frm.doc.success_fee_condition_met) {
        return;
    }

    frm.add_custom_button(__("Create Success Fee Invoice"), () => {
        if (frm.is_dirty()) {
            frappe.msgprint(__("Save the Case and Partner confirmation before creating the Success Fee invoice."));
            return;
        }

        frappe.call({
            method: "law_management.law_management.doctype.case.case.create_success_fee_invoice",
            args: {
                case_name: frm.doc.name
            },
            freeze: true,
            callback(r) {
                if (!r.exc && r.message) {
                    frappe.set_route("Form", "Legal Bill", r.message);
                }
            }
        });
    }, __("Billing"));
}

function update_contingency_breakdown(frm) {
    const settlement = flt(frm.doc.settlement_amount);
    const percentage = flt(frm.doc.percentage_of_recovery);
    const expenses = flt(frm.doc.approved_contingency_expenses);
    const handling = frm.doc.expense_handling;

    let fee_base = settlement;
    if (handling === "Deducted from Settlement (Before Fee)") {
        fee_base = settlement - expenses;
    }

    const fee_amount = fee_base > 0 && percentage > 0
        ? fee_base * percentage / 100
        : 0;
    const reimbursement = handling === "Lawyer Advances Expenses" ? expenses : 0;
    const recovery_expenses = handling === "Client Pays Expenses Upfront" ? 0 : expenses;
    const client_net = settlement > 0 ? settlement - fee_amount - recovery_expenses : 0;

    frm.set_value({
        contingency_fee_base: flt(Math.max(fee_base, 0), 2),
        contingency_fee_amount: flt(Math.max(fee_amount, 0), 2),
        contingency_expense_reimbursement: flt(Math.max(reimbursement, 0), 2),
        contingency_invoice_total: flt(Math.max(fee_amount + reimbursement, 0), 2),
        contingency_client_net_recovery: flt(client_net, 2)
    });
}

function open_hourly_invoice_dialog(frm) {
    const unbilled_logs = (frm.doc.time_logs || [])
        .filter(log => log.date && !log.is_billed)
        .sort((a, b) => a.date.localeCompare(b.date));

    if (!unbilled_logs.length) {
        frappe.msgprint(__("There are no uninvoiced time logs on this Case."));
        return;
    }

    const dialog = new frappe.ui.Dialog({
        title: __("Create Hourly Invoice"),
        fields: [
            {
                fieldname: "from_date",
                fieldtype: "Date",
                label: __("Billing Period From"),
                default: unbilled_logs[0].date,
                reqd: 1
            },
            {
                fieldname: "to_date",
                fieldtype: "Date",
                label: __("Billing Period To"),
                default: unbilled_logs[unbilled_logs.length - 1].date,
                reqd: 1
            }
        ],
        primary_action_label: __("Create Invoice"),
        primary_action(values) {
            frappe.call({
                method: "law_management.law_management.doctype.case.case.create_hourly_invoice",
                args: {
                    case_name: frm.doc.name,
                    from_date: values.from_date,
                    to_date: values.to_date
                },
                freeze: true,
                freeze_message: __("Creating hourly invoice"),
                callback(r) {
                    if (!r.exc && r.message) {
                        dialog.hide();
                        frappe.set_route("Form", "Legal Bill", r.message);
                    }
                }
            });
        }
    });

    dialog.show();
}

function can_only_add_case_team() {
    return !can_manage_case_team()
        && CASE_TEAM_ADD_ROLES.some(role => frappe.user_roles.includes(role));
}

function setup_add_team_member_button(frm) {
    const team_grid = frm.fields_dict.team_members && frm.fields_dict.team_members.grid;
    if (!team_grid) {
        return;
    }

    team_grid.add_custom_button(__('Add Team Member'), () => {
        show_add_team_member_dialog(frm);
    }, 'top');
}

function show_add_team_member_dialog(frm) {
    const dialog = new frappe.ui.Dialog({
        title: __('Add Team Member'),
        fields: [
            {
                label: __('User'),
                fieldname: 'user',
                fieldtype: 'Link',
                options: 'User',
                reqd: 1,
                get_query: () => ({
                    query: "law_management.law_management.doctype.case.case.get_legal_team_users"
                }),
                onchange() {
                    const user = dialog.get_value('user');
                    if (!user) {
                        return;
                    }
                    frappe.call({
                        method: "law_management.law_management.doctype.case.case.get_user_role_mapping",
                        args: { user: user },
                        callback(r) {
                            if (r.message) {
                                dialog.set_value('role', r.message);
                            }
                        }
                    });
                }
            },
            {
                label: __('Role'),
                fieldname: 'role',
                fieldtype: 'Select',
                options: ['Partner', 'Senior Associate', 'Associate', 'Junior Associate', 'Finance'].join('\n'),
                reqd: 1,
                onchange() {
                    const role = dialog.get_value('role');
                    dialog.set_value('billing_rate', STANDARD_BILLING_RATES_USD[role] || 0);
                }
            },
            {
                label: __('Billing Rate (USD / hour)'),
                fieldname: 'billing_rate',
                fieldtype: 'Currency',
                description: __('Filled from the standard rate for the role. Change it if this case uses a different rate.')
            }
        ],
        primary_action_label: __('Add'),
        primary_action(values) {
            if ((frm.doc.team_members || []).some(member => member.user === values.user)) {
                frappe.msgprint(__("{0} is already on this Case team.", [values.user]));
                return;
            }

            if (frm.is_new()) {
                const row = frm.add_child("team_members");
                row.user = values.user;
                row.role = values.role;
                row.currency = "USD";
                row.billing_rate = values.billing_rate || 0;
                frm.refresh_field("team_members");
                dialog.hide();
                return;
            }

            frappe.call({
                method: "law_management.law_management.doctype.case.case.add_case_team_member",
                args: {
                    case: frm.doc.name,
                    user: values.user,
                    role: values.role,
                    billing_rate: values.billing_rate
                },
                freeze: true,
                freeze_message: __("Adding team member"),
                callback(r) {
                    if (r.exc) {
                        return;
                    }
                    dialog.hide();
                    frappe.show_alert({ message: __("Team member added."), indicator: "green" });
                    frm.reload_doc();
                }
            });
        }
    });
    dialog.show();
}

function setup_team_member_grid_buttons(frm) {
    const team_grid = frm.fields_dict.team_members && frm.fields_dict.team_members.grid;
    if (!team_grid) {
        return;
    }

    team_grid.add_custom_button(__('Add Legal Department'), () => {
        add_legal_department_team_members(frm);
    }, 'top');
}

function add_legal_department_team_members(frm) {
    frappe.call({
        method: "law_management.law_management.doctype.case.case.get_legal_department_team_members",
        freeze: true,
        freeze_message: __("Adding legal department team members"),
        callback: function (r) {
            const members = r.message || [];
            if (!members.length) {
                frappe.msgprint(__("No active Legal department users were found."));
                return;
            }

            const existing_users = new Set((frm.doc.team_members || [])
                .map(member => member.user)
                .filter(Boolean));
            let added = 0;
            let skipped = 0;

            members.forEach(member => {
                if (!member.user || existing_users.has(member.user)) {
                    skipped += 1;
                    return;
                }

                let row = frm.add_child("team_members");
                row.user = member.user;
                row.role = member.role;
                row.currency = member.currency || "USD";
                row.billing_rate = member.billing_rate || STANDARD_BILLING_RATES_USD[member.role] || 0;
                existing_users.add(member.user);
                added += 1;
            });

            frm.refresh_field("team_members");

            if (added) {
                frappe.show_alert({
                    message: __("Added {0} legal department team member(s).", [added]),
                    indicator: "green"
                });
            } else {
                frappe.msgprint(__("All Legal department users are already in the Team Members table."));
            }

            if (skipped && added) {
                frappe.show_alert({
                    message: __("{0} existing team member(s) were skipped.", [skipped]),
                    indicator: "blue"
                });
            }
        }
    });
}

function sync_case_child_currencies(frm) {
    const case_currency = frm.doc.currency || "USD";

    (frm.doc.team_members || []).forEach(row => {
        if (row.currency !== "USD") {
            frappe.model.set_value(row.doctype, row.name, "currency", "USD");
        }
    });

    (frm.doc.retainer_schedules || []).forEach(row => {
        if (row.currency !== case_currency) {
            frappe.model.set_value(row.doctype, row.name, "currency", case_currency);
        }
    });

    (frm.doc.milestones || []).forEach(row => {
        if (row.currency !== case_currency) {
            frappe.model.set_value(row.doctype, row.name, "currency", case_currency);
        }
    });
}

function is_case_team_member(frm, user) {
    return (frm.doc.team_members || []).some(member => member.user === user);
}

function remove_time_log_row(frm, cdt, cdn) {
    frm.doc.time_logs = (frm.doc.time_logs || []).filter(row => row.name !== cdn);
    frappe.model.clear_doc(cdt, cdn);
    frm.refresh_field('time_logs');
}

// Patch AssignToDialog to filter users for Case doctype
if (frappe.ui.form.AssignToDialog && !frappe.ui.form.AssignToDialog.prototype._case_filter_patched) {
    const original_get_fields = frappe.ui.form.AssignToDialog.prototype.get_fields;

    frappe.ui.form.AssignToDialog.prototype.get_fields = function () {
        let fields = original_get_fields.call(this);

        if (this.frm && this.frm.doctype === 'Case') {
            const assign_field = fields.find(f => f.fieldname === 'assign_to');
            if (assign_field) {
                // Capture frm for use in the closure
                let frm = this.frm;

                assign_field.get_data = function (txt) {
                    return frappe.call({
                        method: "law_management.law_management.doctype.case.case.get_member_query",
                        args: {
                            doctype: "User",
                            txt: txt || "",
                            searchfield: "full_name",
                            start: 0,
                            page_len: 20,
                            filters: {
                                case_name: frm.doc.name
                            }
                        }
                    }).then(r => {
                        if (r.message) {
                            return r.message.map(d => ({
                                value: d[0],
                                label: d[1] ? `${d[1]} (${d[0]})` : d[0]
                            }));
                        }
                        return [];
                    });
                };
            }
        }
        return fields;
    };

    frappe.ui.form.AssignToDialog.prototype._case_filter_patched = true;
}
