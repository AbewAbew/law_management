from __future__ import annotations

from pathlib import PurePosixPath
from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.naming import make_autoname
from frappe.utils import cint, now_datetime

CREATOR_ROLES = {"Legal Associate", "Legal Partner", "IP Manager", "IP Staff"}
LEGAL_ROLES = {"Legal Associate", "Legal Partner"}
IP_ROLES = {"IP Manager", "IP Staff"}
PROFESSIONAL_ROLES = LEGAL_ROLES | IP_ROLES
PRIVILEGED_ROLES = {"Legal Partner", "System Manager"}
EDITABLE_STATUSES = {"Draft", "Returned for Revision", "Under Review"}
FINAL_STATUSES = {"Approved", "Superseded", "Archived"}
APPROVED_VISIBILITY_STATUSES = ("Approved", "Superseded", "Archived")
VALID_STATUSES = EDITABLE_STATUSES | FINAL_STATUSES
ALLOWED_FILE_EXTENSIONS = {".docx", ".pdf"}
OPINION_FILE_DOCTYPES = {"Legal Opinion", "Legal Opinion Document"}


def _roles(user: str) -> set[str]:
	return set(frappe.get_roles(user))


def _is_privileged(user: str, roles: set[str] | None = None) -> bool:
	return user == "Administrator" or bool(PRIVILEGED_ROLES.intersection(roles or _roles(user)))


def _is_ip_opinion(doc) -> bool:
	return doc.get("practice_area") == "Intellectual Property" or doc.get("matter_doctype") == "IP Case"


def _is_explicitly_permitted(doc, user: str) -> bool:
	if doc.is_new():
		return any(row.user == user for row in doc.get("permitted_users") or [])
	return bool(
		frappe.db.exists(
			"Legal Opinion Access",
			{"parent": doc.name, "parenttype": "Legal Opinion", "user": user},
		)
	)


def _has_matter_access(doc, user: str, roles: set[str] | None = None) -> bool:
	if not doc.get("matter_doctype") or not doc.get("matter_reference"):
		return False

	roles = roles or _roles(user)
	if doc.matter_doctype == "Case":
		return bool(frappe.db.exists("Case Member", {"parent": doc.matter_reference, "user": user}))
	if doc.matter_doctype == "IP Case":
		if not frappe.db.table_exists("IP Case"):
			return False
		return "IP Manager" in roles or frappe.db.get_value(
			"IP Case", doc.matter_reference, "local_agent"
		) == user
	return False


def _practice_group_matches(doc, roles: set[str]) -> bool:
	if doc.get("practice_area") == "General":
		return bool(PROFESSIONAL_ROLES.intersection(roles))
	if doc.get("practice_area") == "Legal":
		return bool(LEGAL_ROLES.intersection(roles))
	if doc.get("practice_area") == "Intellectual Property":
		return bool(IP_ROLES.intersection(roles))
	return False


def _can_read(doc, user: str, roles: set[str] | None = None) -> bool:
	roles = roles or _roles(user)
	if _is_privileged(user, roles):
		return True
	if not PROFESSIONAL_ROLES.intersection(roles):
		return False
	if doc.get("author") == user or doc.get("reviewer") == user or _is_explicitly_permitted(doc, user):
		return True
	if _has_matter_access(doc, user, roles):
		return True
	if "IP Manager" in roles and _is_ip_opinion(doc):
		return True
	if doc.get("status") not in APPROVED_VISIBILITY_STATUSES:
		return False
	if doc.get("confidentiality_level") == "Legal Professionals":
		return True
	if doc.get("confidentiality_level") == "Practice Group":
		return _practice_group_matches(doc, roles)
	return False


def _can_write(doc, user: str, roles: set[str] | None = None) -> bool:
	roles = roles or _roles(user)
	if _is_privileged(user, roles):
		return True
	if doc.get("status") not in EDITABLE_STATUSES:
		return False
	if "IP Manager" in roles and _is_ip_opinion(doc):
		return True
	if doc.get("status") == "Under Review":
		return doc.get("reviewer") == user
	return doc.get("author") == user


def _can_review(doc, user: str, roles: set[str] | None = None) -> bool:
	roles = roles or _roles(user)
	if _is_privileged(user, roles):
		return True
	return _is_ip_opinion(doc) and "IP Manager" in roles and doc.get("reviewer") == user


def _sql_access_condition(user: str) -> str:
	roles = _roles(user)
	if _is_privileged(user, roles):
		return ""
	if not PROFESSIONAL_ROLES.intersection(roles):
		return "1=0"

	escaped_user = frappe.db.escape(user)
	conditions = [
		f"`tabLegal Opinion`.`author` = {escaped_user}",
		f"`tabLegal Opinion`.`reviewer` = {escaped_user}",
		f"""exists (
			select 1 from `tabLegal Opinion Access`
			where `tabLegal Opinion Access`.`parent` = `tabLegal Opinion`.`name`
			and `tabLegal Opinion Access`.`parenttype` = 'Legal Opinion'
			and `tabLegal Opinion Access`.`user` = {escaped_user}
		)""",
		f"""(
			`tabLegal Opinion`.`matter_doctype` = 'Case'
			and exists (
				select 1 from `tabCase Member`
				where `tabCase Member`.`parent` = `tabLegal Opinion`.`matter_reference`
				and `tabCase Member`.`user` = {escaped_user}
			)
		)""",
	]
	if frappe.db.table_exists("IP Case"):
		conditions.append(
			f"""(
				`tabLegal Opinion`.`matter_doctype` = 'IP Case'
				and exists (
					select 1 from `tabIP Case`
					where `tabIP Case`.`name` = `tabLegal Opinion`.`matter_reference`
					and `tabIP Case`.`local_agent` = {escaped_user}
				)
			)"""
		)

	if "IP Manager" in roles:
		conditions.append(
			"(`tabLegal Opinion`.`practice_area` = 'Intellectual Property' "
			"or `tabLegal Opinion`.`matter_doctype` = 'IP Case')"
		)

	approved_statuses = ", ".join(frappe.db.escape(status) for status in APPROVED_VISIBILITY_STATUSES)
	approved_conditions = []
	if PROFESSIONAL_ROLES.intersection(roles):
		approved_conditions.append("`tabLegal Opinion`.`confidentiality_level` = 'Legal Professionals'")
	if LEGAL_ROLES.intersection(roles):
		approved_conditions.append(
			"(`tabLegal Opinion`.`confidentiality_level` = 'Practice Group' "
			"and `tabLegal Opinion`.`practice_area` in ('Legal', 'General'))"
		)
	if IP_ROLES.intersection(roles):
		approved_conditions.append(
			"(`tabLegal Opinion`.`confidentiality_level` = 'Practice Group' "
			"and `tabLegal Opinion`.`practice_area` in ('Intellectual Property', 'General'))"
		)
	if approved_conditions:
		conditions.append(
			f"(`tabLegal Opinion`.`status` in ({approved_statuses}) and ({' or '.join(approved_conditions)}))"
		)

	return f"({' or '.join(conditions)})"


def get_permission_query_conditions(user=None, doctype=None):
	return _sql_access_condition(user or frappe.session.user)


def has_permission(doc, ptype="read", user=None, debug=False):
	user = user or frappe.session.user
	roles = _roles(user)
	if ptype == "delete" and doc.get("status") in FINAL_STATUSES:
		return user == "Administrator"
	if _is_privileged(user, roles):
		return True
	if ptype == "create":
		return bool(CREATOR_ROLES.intersection(roles))
	if ptype in {"read", "select", "print", "email", "export", "report"}:
		return _can_read(doc, user, roles)
	if ptype == "write":
		if doc.flags.get("allow_status_transition"):
			return True
		return _can_write(doc, user, roles)
	return False


def get_file_permission_query_conditions(user=None, doctype=None):
	if not frappe.db.table_exists("Legal Opinion"):
		return ""
	user = user or frappe.session.user
	opinion_condition = _sql_access_condition(user)
	if not opinion_condition:
		return ""

	return f"""(
		coalesce(`tabFile`.`attached_to_doctype`, '') not in ('Legal Opinion', 'Legal Opinion Document')
		or (
			`tabFile`.`attached_to_doctype` = 'Legal Opinion'
			and `tabFile`.`attached_to_name` in (
				select `tabLegal Opinion`.`name` from `tabLegal Opinion`
				where {opinion_condition}
			)
		)
		or (
			`tabFile`.`attached_to_doctype` = 'Legal Opinion Document'
			and `tabFile`.`attached_to_name` in (
				select `tabLegal Opinion Document`.`name`
				from `tabLegal Opinion Document`
				inner join `tabLegal Opinion`
					on `tabLegal Opinion`.`name` = `tabLegal Opinion Document`.`parent`
				where {opinion_condition}
			)
		)
	)"""


def has_file_permission(doc, ptype="read", user=None, debug=False):
	if doc.get("attached_to_doctype") not in OPINION_FILE_DOCTYPES:
		return None

	opinion_name = doc.get("attached_to_name")
	if doc.attached_to_doctype == "Legal Opinion Document":
		opinion_name = frappe.db.get_value("Legal Opinion Document", opinion_name, "parent")
	if not opinion_name or not frappe.db.exists("Legal Opinion", opinion_name):
		return False

	opinion = frappe.get_doc("Legal Opinion", opinion_name)
	if ptype in {"write", "delete"} and opinion.status in FINAL_STATUSES:
		return (user or frappe.session.user) == "Administrator"
	mapped_permission = "read" if ptype in {"read", "select"} else "write"
	return has_permission(opinion, mapped_permission, user=user, debug=debug)


class LegalOpinion(Document):
	def autoname(self):
		self.name = make_autoname("TBeST-OPN-.#####")

	def before_insert(self):
		self.status = "Draft"
		self.author = self.author or frappe.session.user

	def validate(self):
		self._validate_status_and_immutability()
		self._validate_matter()
		self._validate_people()
		self._validate_access_rows()
		self._validate_documents()
		self._validate_supersession()
		self._validate_approval_requirements()

	def on_update(self):
		self._attach_document_files_to_opinion()

	def _validate_status_and_immutability(self):
		if self.status not in VALID_STATUSES:
			frappe.throw(_("Invalid Legal Opinion status."))

		old_doc = self.get_doc_before_save()
		if not old_doc:
			if self.status != "Draft":
				frappe.throw(_("A new Legal Opinion must start in Draft status."))
			return

		if self.status != old_doc.status and not self.flags.get("allow_status_transition"):
			frappe.throw(_("Use the Legal Opinion workflow buttons to change status."))
		if old_doc.status in FINAL_STATUSES and not self.flags.get("allow_final_update"):
			allowed_changes = {"status", "superseded_by", "modified", "modified_by"}
			for fieldname in self.meta.get_valid_columns():
				if fieldname in allowed_changes:
					continue
				if self.get(fieldname) != old_doc.get(fieldname):
					frappe.throw(_("Approved, superseded, and archived opinions are immutable."))
			if self.get("documents") != old_doc.get("documents") or self.get("permitted_users") != old_doc.get(
				"permitted_users"
			):
				frappe.throw(_("Approved, superseded, and archived opinions are immutable."))

	def _validate_matter(self):
		if bool(self.matter_doctype) != bool(self.matter_reference):
			frappe.throw(_("Set both Matter Type and Matter Reference, or leave both blank."))
		if self.matter_doctype and self.matter_doctype not in {"Case", "IP Case"}:
			frappe.throw(_("Matter Type must be Case or IP Case."))
		if self.matter_reference and not frappe.db.exists(self.matter_doctype, self.matter_reference):
			frappe.throw(_("The selected matter does not exist."))
		if self.matter_reference and not _is_privileged(frappe.session.user):
			matter = frappe.get_doc(self.matter_doctype, self.matter_reference)
			if not matter.has_permission("read", user=frappe.session.user):
				frappe.throw(_("You do not have permission to link the selected matter."))

	def _validate_people(self):
		if not self.author:
			frappe.throw(_("Author is required."))
		self._validate_enabled_system_user(self.author, _("Author"))
		author_roles = _roles(self.author)
		if not CREATOR_ROLES.intersection(author_roles):
			frappe.throw(_("Author must have a legal or IP professional role."))
		if self.practice_area == "Legal" and not LEGAL_ROLES.intersection(author_roles):
			frappe.throw(_("A legal opinion Author must have the Legal Partner or Legal Associate role."))
		if self.practice_area == "Intellectual Property" and not (
			{"Legal Partner", "IP Manager", "IP Staff"}.intersection(author_roles)
		):
			frappe.throw(_("An IP opinion Author must have the Legal Partner, IP Manager, or IP Staff role."))
		if not self.reviewer:
			return
		self._validate_enabled_system_user(self.reviewer, _("Reviewer"))
		reviewer_roles = _roles(self.reviewer)
		allowed_roles = {"Legal Partner"}
		if _is_ip_opinion(self):
			allowed_roles.add("IP Manager")
		if not allowed_roles.intersection(reviewer_roles):
			frappe.throw(
				_("Reviewer must have the Legal Partner role, or IP Manager for an IP opinion.")
			)

	def _validate_access_rows(self):
		seen = set()
		for row in self.permitted_users or []:
			if row.user in seen:
				frappe.throw(_("Permitted User {0} is listed more than once.").format(row.user))
			seen.add(row.user)
			self._validate_enabled_system_user(row.user, _("Permitted User"))
			if not PROFESSIONAL_ROLES.intersection(_roles(row.user)):
				frappe.throw(_("Permitted User must have a legal or IP professional role."))

	def _validate_documents(self):
		seen_files = set()
		for row in self.documents or []:
			row.version_label = (row.version_label or str(row.idx)).strip()
			row.uploaded_by = row.uploaded_by or frappe.session.user
			row.uploaded_on = row.uploaded_on or now_datetime()
			if row.file in seen_files:
				frappe.throw(_("The same opinion file cannot be listed more than once."))
			seen_files.add(row.file)
			self._validate_private_document_file(row.file)
			if cint(row.is_final) and row.document_type != "Final Opinion":
				frappe.throw(_("Only a Final Opinion document can be marked as the approved final version."))

	def _validate_private_document_file(self, file_url):
		path = urlparse(file_url or "").path
		if not path.startswith("/private/files/"):
			frappe.throw(_("Legal Opinion documents must be uploaded as private files."))
		if PurePosixPath(path).suffix.lower() not in ALLOWED_FILE_EXTENSIONS:
			frappe.throw(_("Legal Opinion documents must be DOCX or PDF files."))

		file_docs = frappe.get_all(
			"File",
			filters={"file_url": file_url},
			fields=["name", "is_private", "attached_to_doctype", "attached_to_name"],
		)
		if not file_docs or not all(cint(file_doc.is_private) for file_doc in file_docs):
			frappe.throw(_("The uploaded Legal Opinion file is not recorded as private."))
		for file_doc in file_docs:
			attached_doctype = file_doc.attached_to_doctype
			attached_name = file_doc.attached_to_name
			if not attached_doctype or not attached_name:
				continue
			if attached_doctype == "Legal Opinion":
				if attached_name != self.name and frappe.db.exists("Legal Opinion", attached_name):
					frappe.throw(_("An opinion file cannot be reused from another Legal Opinion."))
				continue
			if attached_doctype == "Legal Opinion Document":
				parent = frappe.db.get_value("Legal Opinion Document", attached_name, "parent")
				if parent and parent != self.name:
					frappe.throw(_("An opinion file cannot be reused from another Legal Opinion."))
				continue
			frappe.throw(_("An opinion file cannot be reused from another record."))

	def _validate_supersession(self):
		if not self.supersedes:
			return
		if self.supersedes == self.name:
			frappe.throw(_("A Legal Opinion cannot supersede itself."))
		old_status = frappe.db.get_value("Legal Opinion", self.supersedes, "status")
		if old_status != "Approved":
			frappe.throw(_("Supersedes Opinion must reference an approved Legal Opinion."))

	def _validate_approval_requirements(self):
		if self.status != "Approved":
			return
		if not (self.client_safe_summary or "").strip():
			frappe.throw(_("Client-Safe Summary is required before approval."))
		if not self.reviewer:
			frappe.throw(_("Reviewer is required before approval."))
		final_documents = [row for row in self.documents or [] if cint(row.is_final)]
		if len(final_documents) != 1:
			frappe.throw(_("Mark exactly one Final Opinion document as the approved final version."))

	def _validate_enabled_system_user(self, user, label):
		if not user or not frappe.db.exists(
			"User", {"name": user, "enabled": 1, "user_type": "System User"}
		):
			frappe.throw(_("{0} must be an enabled System User.").format(label))

	def _attach_document_files_to_opinion(self):
		for row in self.documents or []:
			for file_name in frappe.get_all("File", {"file_url": row.file}, pluck="name"):
				frappe.db.set_value(
					"File",
					file_name,
					{
						"attached_to_doctype": "Legal Opinion",
						"attached_to_name": self.name,
						"attached_to_field": "documents",
						"is_private": 1,
					},
					update_modified=False,
				)

	def _transition(self, target_status, comment):
		self.flags.allow_status_transition = True
		if self.status in FINAL_STATUSES:
			self.flags.allow_final_update = True
		self.status = target_status
		self.save()
		self.add_comment("Comment", comment)
		return self

	@frappe.whitelist()
	def submit_for_review(self):
		self.check_permission("write")
		if self.status not in {"Draft", "Returned for Revision"}:
			frappe.throw(_("Only a draft or returned opinion can be submitted for review."))
		if not self.reviewer:
			frappe.throw(_("Select a Reviewer before submitting for review."))
		if not self.documents:
			frappe.throw(_("Upload at least one DOCX or PDF opinion document before review."))
		return self._transition("Under Review", _("Submitted for review."))

	@frappe.whitelist()
	def return_for_revision(self, reason):
		if self.status != "Under Review":
			frappe.throw(_("Only an opinion under review can be returned."))
		if not _can_review(self, frappe.session.user):
			frappe.throw(_("Only the assigned reviewer or a Legal Partner can return this opinion."))
		reason = (reason or "").strip()
		if not reason:
			frappe.throw(_("A return reason is required."))
		return self._transition("Returned for Revision", _("Returned for revision: {0}").format(reason))

	@frappe.whitelist()
	def approve(self):
		if self.status != "Under Review":
			frappe.throw(_("Only an opinion under review can be approved."))
		if not _can_review(self, frappe.session.user):
			frappe.throw(_("Only the assigned reviewer or a Legal Partner can approve this opinion."))
		self.approved_by = frappe.session.user
		self.approved_on = now_datetime()
		self._transition("Approved", _("Opinion approved."))
		if self.supersedes:
			self._mark_superseded_opinion()
		return self

	@frappe.whitelist()
	def archive(self):
		if self.status != "Approved":
			frappe.throw(_("Only an approved opinion can be archived."))
		if not _can_review(self, frappe.session.user):
			frappe.throw(_("Only a Legal Partner or authorized IP Manager can archive this opinion."))
		return self._transition("Archived", _("Opinion archived."))

	def _mark_superseded_opinion(self):
		old_opinion = frappe.get_doc("Legal Opinion", self.supersedes)
		if not _can_review(old_opinion, frappe.session.user):
			frappe.throw(_("You cannot supersede the selected Legal Opinion."))
		old_opinion.flags.allow_status_transition = True
		old_opinion.flags.allow_final_update = True
		old_opinion.status = "Superseded"
		old_opinion.superseded_by = self.name
		old_opinion.save()
		old_opinion.add_comment("Comment", _("Superseded by {0}.").format(self.name))


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_eligible_users(doctype, txt, searchfield, start, page_len, filters):
	roles_for_current_user = _roles(frappe.session.user)
	if not _is_privileged(frappe.session.user, roles_for_current_user) and not CREATOR_ROLES.intersection(
		roles_for_current_user
	):
		frappe.throw(_("You do not have permission to select Legal Opinion users."), frappe.PermissionError)

	purpose = (filters or {}).get("purpose")
	practice_area = (filters or {}).get("practice_area")
	if purpose == "reviewer":
		roles = ["Legal Partner"]
		if practice_area == "Intellectual Property":
			roles.append("IP Manager")
	elif purpose == "author" and practice_area == "Legal":
		roles = ["Legal Associate", "Legal Partner"]
	elif purpose == "author" and practice_area == "Intellectual Property":
		roles = ["IP Manager", "IP Staff", "Legal Partner"]
	else:
		roles = sorted(CREATOR_ROLES)

	return frappe.db.sql(
		"""
		select distinct user.name, user.full_name
		from `tabUser` user
		inner join `tabHas Role` role on role.parent = user.name
		where user.enabled = 1
		and user.user_type = 'System User'
		and role.role in %(roles)s
		and (user.name like %(txt)s or user.full_name like %(txt)s)
		order by user.full_name, user.name
		limit %(start)s, %(page_len)s
		""",
		{
			"roles": roles,
			"txt": f"%{txt}%",
			"start": start,
			"page_len": page_len,
		},
	)
