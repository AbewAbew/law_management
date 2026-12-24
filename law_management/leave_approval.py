"""Leave Application decisions: who may approve/reject, one-click Approve/Reject, email links.

Approvers are the employee's department Leave Approvers (the partners for legal staff)
plus the Leave Approver named on the request; HR Managers and System Managers may also decide.
"""

from urllib.parse import quote, urlencode

import frappe
from frappe import _
from frappe.utils import get_url

from law_management.approval_notifications import _get_configured_approvers

DECIDER_ROLES = {"HR Manager", "System Manager"}
DECISIONS = {"approve": "Approved", "reject": "Rejected"}
# Statuses the applicant may set themselves (a draft request can be withdrawn).
APPLICANT_STATUSES = {"Open", "Cancelled"}


def can_decide_leave(doc, user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	# Nobody approves their own leave, whatever their role.
	if user == frappe.db.get_value("Employee", doc.employee, "user_id"):
		return False
	if DECIDER_ROLES.intersection(frappe.get_roles(user)):
		return True
	return user in _get_configured_approvers(doc)


def validate_leave_status_change(doc, method=None):
	"""Server-side guard: only approvers may set a leave request to Approved/Rejected."""
	if frappe.flags.in_patch or frappe.flags.in_install or frappe.flags.in_migrate:
		return

	status_changed = doc.is_new() or doc.has_value_changed("status")
	if not status_changed or (doc.status or "Open") in APPLICANT_STATUSES:
		return

	if not can_decide_leave(doc):
		frappe.throw(
			_("Only the leave approvers (partners for legal staff) or HR can set a leave request to {0}.").format(
				doc.status
			),
			frappe.PermissionError,
		)


@frappe.whitelist()
def get_leave_decision_context(leave_application):
	doc = frappe.get_doc("Leave Application", leave_application)
	doc.check_permission("read")
	return {
		"can_decide": can_decide_leave(doc),
		"pending": doc.docstatus == 0 and doc.status == "Open",
	}


@frappe.whitelist(methods=["POST"])
def decide_leave_application(leave_application, decision, note=None):
	"""Approve or reject and submit in one step, so the leave is recorded and the employee emailed."""
	status = DECISIONS.get((decision or "").lower())
	if not status:
		frappe.throw(_("Unknown decision: {0}").format(decision))

	doc = frappe.get_doc("Leave Application", leave_application)
	if not can_decide_leave(doc):
		frappe.throw(_("You are not an approver for this leave request."), frappe.PermissionError)
	if doc.docstatus != 0:
		frappe.throw(_("This leave request was already {0}.").format((doc.status or "processed").lower()))

	doc.status = status
	# The approver check above replaces the share/role check; HRMS rules (balance,
	# overlap, self-approval) still run on submit.
	doc.flags.ignore_permissions = True
	doc.submit()

	note = (note or "").strip()
	if note:
		doc.add_comment("Comment", _("{0}: {1}").format(status, note))

	return {"status": doc.status, "docstatus": doc.docstatus}


def _leave_decision_path(leave_application, action=None):
	params = {"leave_application": leave_application}
	if action:
		params["action"] = action
	return "/api/method/law_management.leave_approval.open_leave_decision?" + urlencode(params)


def get_leave_decision_url(leave_application, action=None):
	return get_url(_leave_decision_path(leave_application, action))


@frappe.whitelist(allow_guest=True, methods=["GET"])
def open_leave_decision(leave_application, action=None):
	"""Email link target. Only redirects (never changes anything): to login first if needed,
	then to the leave request, where Approve/Reject is confirmed on screen."""
	action = action if action in DECISIONS else None

	if frappe.session.user == "Guest":
		target = "/login?" + urlencode({"redirect-to": _leave_decision_path(leave_application, action)})
	else:
		target = "/app/leave-application/{0}".format(quote(leave_application, safe=""))
		if action:
			target += "?" + urlencode({"leave_action": action})

	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = target


def get_leave_approver_labels(doc):
	"""Enabled approvers for this request, as 'Full Name (user)'."""
	approvers = _get_configured_approvers(doc)
	if not approvers:
		return []
	rows = frappe.get_all(
		"User",
		filters={"name": ("in", approvers), "enabled": 1},
		fields=["name", "full_name"],
	)
	names = {row.name: row.full_name for row in rows}
	return [f"{names[user]} ({user})" if names.get(user) else user for user in approvers if user in names]


def set_all_leave_approvers(doc, method=None):
	"""Show every approver on the form (HRMS's Leave Approver field holds only one)."""
	doc.custom_all_leave_approvers = "\n".join(get_leave_approver_labels(doc))


@frappe.whitelist()
def preview_leave_approvers(employee=None, department=None, leave_approver=None):
	"""For the unsaved form: who will be emailed for this employee."""
	if not employee:
		return ""
	if not frappe.has_permission("Employee", "read", employee) and frappe.db.get_value(
		"Employee", employee, "user_id"
	) != frappe.session.user:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	doc = frappe._dict(
		doctype="Leave Application", employee=employee, department=department, leave_approver=leave_approver
	)
	return "\n".join(get_leave_approver_labels(doc))
