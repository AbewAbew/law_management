import unittest
from unittest.mock import Mock, patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.file_manager import save_file

from law_management.law_management.doctype.legal_opinion import legal_opinion


def ensure_frappe_test_context():
	if not getattr(frappe.local, "flags", None) or not getattr(frappe.local, "db", None):
		site = frappe.local.site
		sites_path = frappe.local.sites_path
		frappe.init(site, sites_path=sites_path, force=True)
		frappe.connect()
	frappe.flags.in_test = True


class LocalContextTestCase(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		ensure_frappe_test_context()
		super().setUpClass()


def opinion(**values):
	doc = frappe._dict(
		name="TBeST-OPN-00001",
		status="Draft",
		practice_area="Legal",
		confidentiality_level="Matter Restricted",
		author="author@example.com",
		reviewer="partner@example.com",
		matter_doctype=None,
		matter_reference=None,
		permitted_users=[],
	)
	doc.update(values)
	doc.is_new = lambda: True
	return doc


class TestLegalOpinionPermissions(LocalContextTestCase):
	def test_finance_and_hr_cannot_read_opinions(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				with patch.object(legal_opinion.frappe, "get_roles", return_value=[role]):
					self.assertFalse(
						legal_opinion.has_permission(
							opinion(), ptype="read", user="office@example.com"
						)
					)

	def test_partner_has_full_opinion_access(self):
		with patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Partner"]):
			self.assertTrue(
				legal_opinion.has_permission(
					opinion(), ptype="read", user="partner@example.com"
				)
			)

	def test_approved_legal_professional_opinion_is_visible_to_associate(self):
		doc = opinion(status="Approved", confidentiality_level="Legal Professionals")
		with patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Associate"]):
			self.assertTrue(legal_opinion._can_read(doc, "associate@example.com"))

	def test_draft_is_hidden_from_unrelated_associate(self):
		with patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Associate"]):
			self.assertFalse(legal_opinion._can_read(opinion(), "associate@example.com"))

	def test_case_team_member_can_read_restricted_opinion(self):
		doc = opinion(matter_doctype="Case", matter_reference="CASE-00001")
		with (
			patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Associate"]),
			patch.object(legal_opinion.frappe.db, "exists", return_value=True),
		):
			self.assertTrue(legal_opinion._can_read(doc, "associate@example.com"))

	def test_final_opinion_cannot_be_deleted_by_partner(self):
		doc = opinion(status="Approved")
		with patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Partner"]):
			self.assertFalse(
				legal_opinion.has_permission(doc, ptype="delete", user="partner@example.com")
			)

	def test_final_opinion_file_cannot_be_changed_by_owner(self):
		file_doc = frappe._dict(
			attached_to_doctype="Legal Opinion",
			attached_to_name="TBeST-OPN-00001",
			owner="associate@example.com",
		)
		with (
			patch.object(legal_opinion.frappe.db, "exists", return_value=True),
			patch.object(
				legal_opinion.frappe,
				"get_doc",
				return_value=opinion(status="Approved"),
			),
		):
			self.assertFalse(
				legal_opinion.has_file_permission(
					file_doc, ptype="delete", user="associate@example.com"
				)
			)

	def test_file_list_condition_is_restricted_for_associate(self):
		with (
			patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Associate"]),
			patch.object(legal_opinion.frappe.db, "table_exists", return_value=True),
		):
			condition = legal_opinion.get_file_permission_query_conditions("associate@example.com")

		self.assertIn("`tabFile`.`attached_to_doctype` = 'Legal Opinion'", condition)
		self.assertIn("`tabLegal Opinion`.`author`", condition)

	def test_non_opinion_file_defers_to_frappe_permission(self):
		file_doc = frappe._dict(attached_to_doctype="Case", attached_to_name="CASE-00001")
		self.assertIsNone(legal_opinion.has_file_permission(file_doc, user="associate@example.com"))

	def test_finance_cannot_query_eligible_opinion_users(self):
		with (
			patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Finance"]),
			patch.object(
				legal_opinion.frappe.local,
				"session",
				frappe._dict(user="finance@example.com"),
			),
			self.assertRaises(frappe.PermissionError),
		):
			legal_opinion.get_eligible_users("User", "", "name", 0, 20, {})


class TestLegalOpinionDocuments(LocalContextTestCase):
	def test_public_file_is_rejected(self):
		fake_opinion = frappe._dict(name="TBeST-OPN-00001")
		with self.assertRaises(frappe.ValidationError):
			legal_opinion.LegalOpinion._validate_private_document_file(
				fake_opinion, "/files/opinion.pdf"
			)

	def test_non_document_file_is_rejected(self):
		fake_opinion = frappe._dict(name="TBeST-OPN-00001")
		with self.assertRaises(frappe.ValidationError):
			legal_opinion.LegalOpinion._validate_private_document_file(
				fake_opinion, "/private/files/opinion.jpg"
			)

	def test_file_attached_to_unrelated_record_is_rejected(self):
		fake_opinion = frappe._dict(name="TBeST-OPN-00001")
		file_record = frappe._dict(
			name="FILE-00001",
			is_private=1,
			attached_to_doctype="Case",
			attached_to_name="CASE-00001",
		)
		with (
			patch.object(legal_opinion.frappe, "get_all", return_value=[file_record]),
			self.assertRaises(frappe.ValidationError),
		):
			legal_opinion.LegalOpinion._validate_private_document_file(
				fake_opinion, "/private/files/opinion.pdf"
			)

	def test_author_must_have_professional_role(self):
		fake_opinion = frappe._dict(
			author="finance@example.com", reviewer=None, practice_area="Legal"
		)
		fake_opinion._validate_enabled_system_user = Mock()
		with (
			patch.object(legal_opinion.frappe, "get_roles", return_value=["Legal Finance"]),
			self.assertRaises(frappe.ValidationError),
		):
			legal_opinion.LegalOpinion._validate_people(fake_opinion)

	def test_ip_only_user_cannot_be_author_of_legal_opinion(self):
		fake_opinion = frappe._dict(
			author="ip@example.com", reviewer=None, practice_area="Legal"
		)
		fake_opinion._validate_enabled_system_user = Mock()
		with (
			patch.object(legal_opinion.frappe, "get_roles", return_value=["IP Staff"]),
			self.assertRaises(frappe.ValidationError),
		):
			legal_opinion.LegalOpinion._validate_people(fake_opinion)


class TestLegalOpinionLifecycle(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		ensure_frappe_test_context()
		super().setUpClass()

	def create_user_with_role(self, role):
		email = f"legal-opinion-{frappe.generate_hash(length=10)}@example.com"
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
			}
		).insert(ignore_permissions=True)
		user.add_roles(role)
		return user.name

	def test_private_document_review_approval_and_lock(self):
		file_doc = save_file(
			f"opinion-{frappe.generate_hash(length=8)}.docx",
			frappe.generate_hash(length=32).encode(),
			None,
			None,
			is_private=1,
		)
		doc = frappe.get_doc(
			{
				"doctype": "Legal Opinion",
				"title": "Integration Test Opinion",
				"practice_area": "Legal",
				"category": "Testing",
				"client_safe_summary": "A non-confidential test summary.",
				"author": "Administrator",
				"reviewer": "Administrator",
				"documents": [
					{
						"document_type": "Final Opinion",
						"version_label": "1.0",
						"file": file_doc.file_url,
						"is_final": 1,
					}
				],
			}
		).insert()

		self.assertEqual(doc.status, "Draft")
		self.assertEqual(
			frappe.db.get_value(
				"File", file_doc.name, ["attached_to_doctype", "attached_to_name"]
			),
			("Legal Opinion", doc.name),
		)

		doc.submit_for_review()
		self.assertEqual(doc.status, "Under Review")
		doc.approve()
		self.assertEqual(doc.status, "Approved")
		self.assertEqual(doc.approved_by, "Administrator")

		doc.title = "An impermissible approved-record edit"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_list_form_and_file_permissions_stay_aligned(self):
		self.addCleanup(frappe.set_user, "Administrator")
		partner = self.create_user_with_role("Legal Partner")
		author = self.create_user_with_role("Legal Associate")
		unrelated_associate = self.create_user_with_role("Legal Associate")
		finance = self.create_user_with_role("Legal Finance")

		file_doc = save_file(
			f"restricted-opinion-{frappe.generate_hash(length=8)}.docx",
			frappe.generate_hash(length=32).encode(),
			None,
			None,
			is_private=1,
		)
		doc = frappe.get_doc(
			{
				"doctype": "Legal Opinion",
				"title": "Restricted Permission Test",
				"practice_area": "Legal",
				"category": "Testing",
				"client_safe_summary": "A safe summary.",
				"confidentiality_level": "Legal Professionals",
				"author": author,
				"reviewer": partner,
				"documents": [
					{
						"document_type": "Final Opinion",
						"version_label": "1.0",
						"file": file_doc.file_url,
						"is_final": 1,
					}
				],
			}
		).insert()
		file_doc.reload()

		self.assertTrue(frappe.has_permission("Legal Opinion", doc=doc, user=author))
		self.assertFalse(
			frappe.has_permission("Legal Opinion", doc=doc, user=unrelated_associate)
		)
		self.assertFalse(frappe.has_permission("Legal Opinion", doc=doc, user=finance))
		self.assertFalse(frappe.has_permission("File", doc=file_doc, user=finance))

		frappe.set_user(unrelated_associate)
		self.assertEqual(frappe.get_list("Legal Opinion", filters={"name": doc.name}), [])
		frappe.set_user(author)
		self.assertEqual(
			frappe.get_list("Legal Opinion", filters={"name": doc.name}, pluck="name"),
			[doc.name],
		)
		doc.submit_for_review()

		frappe.set_user(partner)
		doc.approve()
		self.assertTrue(
			frappe.has_permission("Legal Opinion", doc=doc, user=unrelated_associate)
		)
		self.assertTrue(frappe.has_permission("File", doc=file_doc, user=unrelated_associate))
		frappe.set_user(unrelated_associate)
		self.assertEqual(
			frappe.get_list("Legal Opinion", filters={"name": doc.name}, pluck="name"),
			[doc.name],
		)
		frappe.set_user("Administrator")
