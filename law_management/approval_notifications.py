import frappe
from frappe.utils import formatdate, get_url_to_form


APPROVAL_CONFIG = {
	"Leave Application": {
		"approver_field": "leave_approver",
		"department_parentfield": "leave_approvers",
		"label": "Leave Application",
	},
	"Expense Claim": {
		"approver_field": "expense_approver",
		"department_parentfield": "expense_approvers",
		"label": "Expense Claim",
	},
}


def _get_employee_info(employee):
	if not employee:
		return frappe._dict()

	return frappe.db.get_value(
		"Employee",
		employee,
		["user_id", "department", "employee_name"],
		as_dict=True,
	) or frappe._dict()


def _unique(values):
	seen = set()
	result = []

	for value in values:
		if value and value not in seen:
			seen.add(value)
			result.append(value)

	return result


def _get_configured_approvers(doc):
	config = APPROVAL_CONFIG.get(doc.doctype)
	if not config:
		return []

	approvers = []
	explicit_approver = doc.get(config["approver_field"])
	if explicit_approver:
		approvers.append(explicit_approver)

	employee_info = _get_employee_info(doc.get("employee"))
	department = doc.get("department") or employee_info.get("department")

	if department:
		approvers.extend(
			row.approver
			for row in frappe.get_all(
				"Department Approver",
				filters={
					"parent": department,
					"parentfield": config["department_parentfield"],
				},
				fields=["approver"],
				order_by="idx asc",
			)
		)

	employee_user = employee_info.get("user_id")
	return [user for user in _unique(approvers) if user != employee_user]


def _get_enabled_user_emails(users):
	if not users:
		return []

	user_rows = frappe.get_all(
		"User",
		filters={"name": ["in", users], "enabled": 1},
		fields=["name", "email"],
	)
	email_by_user = {
		row.name: row.email or (row.name if "@" in row.name else None)
		for row in user_rows
	}

	return _unique(email_by_user.get(user) for user in users)


def _share_with_approvers(doc, approvers):
	for user in approvers:
		frappe.share.add_docshare(
			doc.doctype,
			doc.name,
			user,
			read=1,
			write=1,
			submit=1,
			flags={"ignore_share_permission": True},
		)


def _long_date(value):
	return formatdate(value, "dd MMMM yyyy") if value else "-"


def _email_button(url, label, color):
	return (
		f'<a href="{url}" style="display:inline-block;margin:0 8px 8px 0;padding:10px 22px;'
		f"background:{color};color:#ffffff;text-decoration:none;border-radius:6px;"
		f'font-weight:600;font-size:15px">{label}</a>'
	)


def _format_approval_message(doc):
	employee_info = _get_employee_info(doc.get("employee"))
	employee_name = doc.get("employee_name") or employee_info.get("employee_name") or doc.get("employee")
	department = doc.get("department") or employee_info.get("department") or "-"
	link = get_url_to_form(doc.doctype, doc.name)

	lines = [
		f"<p>{employee_name} created a {doc.doctype} that needs approval.</p>",
		"<ul>",
		f"<li><b>Document:</b> {doc.name}</li>",
		f"<li><b>Department:</b> {department}</li>",
	]

	if doc.doctype == "Leave Application":
		lines.extend(
			[
				f"<li><b>Leave Type:</b> {doc.get('leave_type') or '-'}</li>",
				f"<li><b>From:</b> {_long_date(doc.get('from_date'))}</li>",
				f"<li><b>To:</b> {_long_date(doc.get('to_date'))}</li>",
				f"<li><b>Total Leave Days:</b> {doc.get('total_leave_days') or '-'}</li>",
			]
		)
	else:
		lines.extend(
			[
				f"<li><b>Total Claimed Amount:</b> {doc.get('grand_total') or doc.get('total_claimed_amount') or '-'}</li>",
				f"<li><b>Approval Status:</b> {doc.get('approval_status') or '-'}</li>",
			]
		)

	lines.append("</ul>")

	if doc.doctype == "Leave Application":
		from law_management.leave_approval import get_leave_decision_url

		# Each button opens this exact request (after login) and asks to confirm the decision.
		lines.append(
			"<p>"
			+ _email_button(get_leave_decision_url(doc.name, "approve"), "Approve", "#15803d")
			+ _email_button(get_leave_decision_url(doc.name, "reject"), "Reject", "#b91c1c")
			+ _email_button(get_leave_decision_url(doc.name), "Open request", "#374151")
			+ "</p>"
		)
	else:
		lines.append(f'<p><a href="{link}">Open {doc.doctype}</a></p>')

	lines.append("<p>This message was sent to all configured approvers for the employee's department.</p>")

	return "\n".join(lines)


def _employee_display_name(doc):
	return " ".join((doc.get("employee_name") or doc.get("employee") or "").split())


def _approval_subject(doc):
	employee_name = _employee_display_name(doc)
	if doc.doctype == "Leave Application":
		days = frappe.utils.flt(doc.get("total_leave_days"))
		days_text = f", {days:g} day{'' if days == 1 else 's'}" if days else ""
		leave_type = f" ({doc.leave_type})" if doc.get("leave_type") else ""
		return f"Leave request: {employee_name}{days_text}{leave_type} - needs your approval ({doc.name})"
	return f"{doc.doctype}: {employee_name} - needs your approval ({doc.name})"


def _send_bell_notifications(doc, approvers):
	"""In-app notifications for every approver, not only the one in the approver field.

	HRMS itself notifies just that single approver (bell in the mobile/PWA app), so
	the other partners never saw the request inside the system.
	"""
	employee_user = _get_employee_info(doc.get("employee")).get("user_id")
	from_user = employee_user or frappe.session.user
	single_approver = doc.get(APPROVAL_CONFIG[doc.doctype]["approver_field"])
	subject = f"<b>{frappe.utils.escape_html(_employee_display_name(doc))}</b> sent a {doc.doctype} for your approval: {doc.name}"

	for user in approvers:
		if not frappe.db.get_value("User", user, "enabled"):
			continue
		try:
			# "Alert" type: shows in the desk bell without sending another email.
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"for_user": user,
					"from_user": from_user,
					"type": "Alert",
					"document_type": doc.doctype,
					"document_name": doc.name,
					"subject": subject,
				}
			).insert(ignore_permissions=True)

			# HRMS already sends the PWA notification to the single approver.
			if user != single_approver and frappe.db.exists("DocType", "PWA Notification"):
				frappe.get_doc(
					{
						"doctype": "PWA Notification",
						"from_user": from_user,
						"to_user": user,
						"message": subject,
						"reference_document_type": doc.doctype,
						"reference_document_name": doc.name,
					}
				).insert(ignore_permissions=True)
		except Exception:
			# A notification problem must never block saving the request or the email.
			frappe.log_error(title=f"Approval bell notification failed: {doc.name} -> {user}")


def _notify_all_configured_approvers(doc):
	approvers = _get_configured_approvers(doc)
	if not approvers:
		return

	_share_with_approvers(doc, approvers)

	recipients = _get_enabled_user_emails(approvers)
	if not recipients:
		return

	_send_bell_notifications(doc, approvers)

	frappe.sendmail(
		recipients=recipients,
		subject=_approval_subject(doc),
		message=_format_approval_message(doc),
		reference_doctype=doc.doctype,
		reference_name=doc.name,
	)


def notify_leave_application_approvers(doc, method=None):
	_notify_all_configured_approvers(doc)


def notify_expense_claim_approvers(doc, method=None):
	_notify_all_configured_approvers(doc)


def share_leave_application_with_approvers(doc, method=None):
	_share_with_approvers(doc, _get_configured_approvers(doc))


def share_expense_claim_with_approvers(doc, method=None):
	_share_with_approvers(doc, _get_configured_approvers(doc))
