import re
import tempfile
import unittest
from pathlib import Path

from law_management.wiki_manual import (
	SPACE_ROUTE,
	build_manual_pages,
	get_manual_directory,
	parse_manual_file,
	rewrite_manual_links,
	route_for_filename,
	sidebar_group,
)


class TestWikiManual(unittest.TestCase):
	def test_routes_keep_readme_at_the_space_root(self):
		self.assertEqual(route_for_filename("README.md"), SPACE_ROUTE)
		self.assertEqual(route_for_filename("03-user-accounts.md"), f"{SPACE_ROUTE}/03-user-accounts")

	def test_relative_markdown_links_become_wiki_links(self):
		content = (
			"[Contents](README.md) [Next](02-roles-and-permissions.md#permission-checklist) "
			"[Cloud](https://lpms.tbestlaw.com/app/case/)"
		)
		self.assertEqual(
			rewrite_manual_links(content),
			f"[Contents](/{SPACE_ROUTE}) "
			f"[Next](/{SPACE_ROUTE}/02-roles-and-permissions#permission-checklist) "
			"[Cloud](https://lpms.tbestlaw.com/app/case/)",
		)

	def test_parser_uses_first_heading_as_title(self):
		with tempfile.TemporaryDirectory() as directory:
			path = Path(directory) / "01-test.md"
			path.write_text("# 1. Test Page\n\nBody\n", encoding="utf-8")
			page = parse_manual_file(path)

		self.assertEqual(page.title, "1. Test Page")
		self.assertEqual(page.content, "Body\n")
		self.assertEqual(page.parent_label, "Getting Started and Access")

	def test_real_manual_is_complete_and_has_no_source_links_after_transform(self):
		pages = build_manual_pages()
		self.assertEqual(len(pages), 33)
		self.assertEqual(pages[0].filename, "README.md")
		self.assertEqual(pages[1].filename, "01-getting-started.md")
		self.assertEqual(pages[-1].filename, "KNOWN-LIMITATIONS-AND-FIX-BACKLOG.md")
		self.assertEqual(len({page.route for page in pages}), len(pages))
		for page in pages:
			self.assertNotRegex(page.content, r"\]\([^)]*\.md(?:#[^)]*)?\)")

	def test_every_relative_markdown_link_has_a_source_file(self):
		manual_directory = get_manual_directory()
		filenames = {path.name for path in manual_directory.glob("*.md")}
		for path in manual_directory.glob("*.md"):
			content = path.read_text(encoding="utf-8")
			for target in re.findall(r"\]\(([^\s)#]+\.md)(?:#[^\s)]*)?\)", content):
				self.assertIn(Path(target).name, filenames, f"Broken link in {path.name}: {target}")

	def test_sidebar_groups_follow_manual_parts(self):
		self.assertEqual(sidebar_group("09-expense-claims.md"), "Expense Claims")
		self.assertEqual(sidebar_group("17-ip-cases.md"), "Intellectual Property")
		self.assertEqual(
			sidebar_group("FIRM-DECISIONS-QUESTIONNAIRE.md"),
			"Governance and Reference",
		)


if __name__ == "__main__":
	unittest.main()
