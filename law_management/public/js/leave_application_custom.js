
frappe.ui.form.on('Leave Application', {
    refresh: function (frm) {
        if (frm.is_new() && !frm.doc.employee) {
            frappe.call({
                method: "frappe.client.get_value",
                args: {
                    doctype: "Employee",
                    filters: {
                        user_id: frappe.session.user,
                        status: "Active"
                    },
                    fieldname: "name"
                },
                callback: function (r) {
                    if (r.message && r.message.name) {
                        frm.set_value('employee', r.message.name);
                    }
                }
            });
        }

        if (frm.is_new()) {
            // The applicant cannot approve their own request.
            frm.set_df_property('status', 'read_only', 1);
            return;
        }

        setup_leave_decision(frm);
    },

    employee(frm) { refresh_all_leave_approvers(frm); },
    department(frm) { refresh_all_leave_approvers(frm); },
    leave_approver(frm) { refresh_all_leave_approvers(frm); },

    after_save(frm) {
        if (frm.doc.docstatus === 0 && frm.doc.status === 'Open' && frm.doc.owner === frappe.session.user) {
            frappe.show_alert({
                message: __('Saved and sent to your approvers. You will get an email once it is approved or rejected.'),
                indicator: 'green'
            }, 8);
        }
    }
});

const LEAVE_DECISION_METHOD = 'law_management.leave_approval';

function take_leave_action_from_link() {
    // Set by the Approve / Reject buttons in the approval email.
    const options = frappe.route_options || {};
    const action = options.leave_action;
    if (action) {
        delete options.leave_action;
    }
    if (window.location.search.includes('leave_action')) {
        window.history.replaceState(null, '', window.location.pathname);
    }
    return ['approve', 'reject'].includes(action) ? action : null;
}

function setup_leave_decision(frm) {
    const link_action = take_leave_action_from_link();

    frappe.call({
        method: `${LEAVE_DECISION_METHOD}.get_leave_decision_context`,
        args: { leave_application: frm.doc.name },
        callback(r) {
            const ctx = r.message || {};
            frm.set_df_property('status', 'read_only', ctx.can_decide && frm.doc.docstatus === 0 ? 0 : 1);

            if (ctx.pending && !frm.is_dirty()) {
                // Approve/Reject below submits in one step; staff cannot submit at all.
                // Hide Frappe's own Submit button and "Submit ... to confirm" note.
                frm.page.clear_primary_action();
                frm.set_intro("");
            }

            if (!ctx.can_decide || !ctx.pending) {
                if (link_action && frm.doc.docstatus !== 0) {
                    frappe.msgprint(__('This leave request has already been {0}.', [(frm.doc.status || '').toLowerCase()]));
                }
                return;
            }

            show_leave_decision_banner(frm);
            frm.add_custom_button(__('Reject'), () => confirm_leave_decision(frm, 'reject'))
                .removeClass('btn-default btn-secondary').addClass('btn-danger');
            frm.add_custom_button(__('Approve'), () => confirm_leave_decision(frm, 'approve'))
                .removeClass('btn-default btn-secondary').addClass('btn-success');

            if (link_action) {
                confirm_leave_decision(frm, link_action);
            }
        }
    });
}

function show_leave_decision_banner(frm) {
    const days = frm.doc.total_leave_days || 0;
    const fmt = (d) => d ? frappe.datetime.str_to_user(d) : '';
    const html = `
        <div class="leave-decision-banner" style="display:flex;flex-wrap:wrap;align-items:center;gap:12px;justify-content:space-between;width:100%">
            <div style="font-size:15px">
                <b>${frappe.utils.escape_html(frm.doc.employee_name || frm.doc.employee)}</b>
                ${__('is waiting for your decision')}:
                ${frappe.utils.escape_html(frm.doc.leave_type || '')},
                ${fmt(frm.doc.from_date)} &ndash; ${fmt(frm.doc.to_date)} (${days} ${__('day(s)')})
            </div>
            <div style="display:flex;gap:10px">
                <button class="btn btn-success btn-lg leave-approve" style="min-width:130px;font-weight:600">${__('Approve')}</button>
                <button class="btn btn-danger btn-lg leave-reject" style="min-width:130px;font-weight:600">${__('Reject')}</button>
            </div>
        </div>`;
    frm.dashboard.set_headline(html, 'yellow');
    const $wrapper = frm.dashboard.wrapper;
    $wrapper.find('.leave-approve').off('click').on('click', () => confirm_leave_decision(frm, 'approve'));
    $wrapper.find('.leave-reject').off('click').on('click', () => confirm_leave_decision(frm, 'reject'));
}

function confirm_leave_decision(frm, decision) {
    if (frm.is_dirty()) {
        frappe.msgprint(__('Please save your changes first.'));
        return;
    }
    const approving = decision === 'approve';
    const dialog = new frappe.ui.Dialog({
        title: approving ? __('Approve leave request') : __('Reject leave request'),
        fields: [
            {
                fieldtype: 'HTML',
                options: `<p>${approving
                    ? __('Approve {0} day(s) of {1} for {2}? The leave is recorded and {2} is emailed.', [frm.doc.total_leave_days || 0, frappe.utils.escape_html(frm.doc.leave_type || ''), frappe.utils.escape_html(frm.doc.employee_name || '')])
                    : __('Reject this leave request from {0}? They will be emailed.', [frappe.utils.escape_html(frm.doc.employee_name || '')])}</p>`
            },
            {
                fieldname: 'note',
                fieldtype: 'Small Text',
                label: approving ? __('Note (optional)') : __('Reason (optional)')
            }
        ],
        primary_action_label: approving ? __('Approve') : __('Reject'),
        primary_action(values) {
            dialog.hide();
            frappe.call({
                method: `${LEAVE_DECISION_METHOD}.decide_leave_application`,
                args: { leave_application: frm.doc.name, decision: decision, note: values.note },
                freeze: true,
                freeze_message: approving ? __('Approving...') : __('Rejecting...'),
                callback(r) {
                    if (r.exc) {
                        return;
                    }
                    frappe.show_alert({
                        message: approving ? __('Leave approved') : __('Leave rejected'),
                        indicator: approving ? 'green' : 'red'
                    });
                    frm.reload_doc();
                }
            });
        }
    });
    dialog.get_primary_btn().removeClass('btn-primary').addClass(approving ? 'btn-success' : 'btn-danger');
    dialog.show();
}

function refresh_all_leave_approvers(frm) {
    // Show every partner/approver who will be emailed, before the request is saved.
    if (frm.doc.docstatus !== 0 || !frm.doc.employee) {
        return;
    }
    frappe.call({
        method: `${LEAVE_DECISION_METHOD}.preview_leave_approvers`,
        args: {
            employee: frm.doc.employee,
            department: frm.doc.department,
            leave_approver: frm.doc.leave_approver
        },
        callback(r) {
            if (r.message !== undefined && r.message !== frm.doc.custom_all_leave_approvers) {
                frm.set_value('custom_all_leave_approvers', r.message || '');
            }
        }
    });
}
