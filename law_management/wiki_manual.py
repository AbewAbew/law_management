from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import frappe

SPACE_ROUTE = "tbest-manual"
SPACE_NAME = "TBeST LPMS User Manual"
MANAGED_MARKER = "law_management:user_manual"
SYNC_MESSAGE = "Synchronize from the law_management Markdown user manual"

_HEADING_PATTERN = re.compile(r"\A#\s+(.+?)\r?\n(?:\r?\n)?")
_MARKDOWN_LINK_PATTERN = re.compile(
	r"(?P<prefix>\]\()(?P<path>[^\s)#]+\.md)(?P<fragment>#[^\s)]+)?(?P<suffix>\))"
)


@dataclass(frozen=True)
class ManualPage:
	filename: str
	title: str
	route: str
	content: str
	parent_label: str


def get_manual_directory() -> Path:
	return Path(__file__).resolve().parent.parent / "user manual"


def route_for_filename(filename: str) -> str:
	if filename.casefold() == "readme.md":
		return SPACE_ROUTE
	return f"{SPACE_ROUTE}/{Path(filename).stem.casefold()}"


def sidebar_group(filename: str) -> str:
	if filename.casefold() == "readme.md":
		return "Overview"

	match = re.match(r"^(\d{2})-", filename)
	if not match:
		return "Governance and Reference"

	chapter = int(match.group(1))
	if chapter <= 2:
		return "Getting Started and Access"
	if chapter <= 5:
		return "User and Employee Administration"
	if chapter <= 8:
		return "Leave Management"
	if chapter == 9:
		return "Expense Claims"
	if chapter <= 15:
		return "Clients, Cases, and Billing"
	if chapter <= 23:
		return "Intellectual Property"
	if chapter <= 26:
		return "Shared Operations"
	return "Control, Maintenance, and Support"


def rewrite_manual_links(content: str) -> str:
	def replace_link(match: re.Match) -> str:
		filename = Path(match.group("path")).name
		route = route_for_filename(filename)
		fragment = match.group("fragment") or ""
		return f'{match.group("prefix")}/{route}{fragment}{match.group("suffix")}'

	return _MARKDOWN_LINK_PATTERN.sub(replace_link, content)


def parse_manual_file(path: Path) -> ManualPage:
	content = path.read_text(encoding="utf-8")
	heading = _HEADING_PATTERN.match(content)
	if not heading:
		raise ValueError(f"{path.name} must begin with a level-one Markdown heading")

	title = heading.group(1).strip()
	body = rewrite_manual_links(content[heading.end() :].rstrip() + "\n")
	return ManualPage(
		filename=path.name,
		title=title,
		route=route_for_filename(path.name),
		content=body,
		parent_label=sidebar_group(path.name),
	)


def build_manual_pages(manual_directory: Path | None = None) -> list[ManualPage]:
	manual_directory = manual_directory or get_manual_directory()
	if not manual_directory.is_dir():
		raise FileNotFoundError(f"User manual directory not found: {manual_directory}")

	paths = sorted(
		manual_directory.glob("*.md"),
		key=lambda path: (
			path.name.casefold() != "readme.md",
			0 if re.match(r"^\d{2}-", path.name) else 1,
			path.name.casefold(),
		),
	)
	if not paths:
		raise ValueError(f"No Markdown files found in {manual_directory}")
	return [parse_manual_file(path) for path in paths]


def _require_wiki() -> None:
	if "wiki" not in frappe.get_installed_apps():
		frappe.throw(
			"Frappe Wiki is not installed on this site. Install the pinned Wiki app before syncing the manual."
		)


def _sync_page(page_data: ManualPage) -> tuple[str, str]:
	page_name = frappe.db.get_value("Wiki Page", {"route": page_data.route}, "name")
	if not page_name:
		page = frappe.get_doc(
			{
				"doctype": "Wiki Page",
				"title": page_data.title,
				"route": page_data.route,
				"content": page_data.content,
				"published": 1,
				"allow_guest": 0,
				"meta_keywords": MANAGED_MARKER,
			}
		)
		page.insert()
		return page.name, "created"

	page = frappe.get_doc("Wiki Page", page_name)
	if MANAGED_MARKER not in (page.meta_keywords or ""):
		frappe.throw(
			f"Wiki route '{page_data.route}' already exists and is not managed by law_management."
		)

	content_changed = page.title != page_data.title or page.content != page_data.content
	settings_changed = not page.published or page.allow_guest or page.meta_keywords != MANAGED_MARKER
	if content_changed:
		page.update_page(
			page_data.title,
			page_data.content,
			SYNC_MESSAGE,
			raised_by=frappe.session.user,
		)
	if settings_changed:
		page.published = 1
		page.allow_guest = 0
		page.meta_keywords = MANAGED_MARKER
		page.save()

	return page.name, "updated" if content_changed or settings_changed else "unchanged"


def _sync_space(pages: list[ManualPage], page_names: dict[str, str]) -> str:
	space_name = frappe.db.get_value("Wiki Space", {"route": SPACE_ROUTE}, "name")
	space = frappe.get_doc("Wiki Space", space_name) if space_name else frappe.new_doc("Wiki Space")
	space.route = SPACE_ROUTE
	space.space_name = SPACE_NAME
	space.set("wiki_sidebars", [])
	for page in pages:
		space.append(
			"wiki_sidebars",
			{
				"wiki_page": page_names[page.route],
				"parent_label": page.parent_label,
				"hide_on_sidebar": 0,
			},
		)
	space.save()
	return space.name


def _configure_private_wiki() -> None:
	settings = frappe.get_single("Wiki Settings")
	settings.disable_guest_access = 1
	settings.default_wiki_space = SPACE_ROUTE
	settings.enable_table_of_contents = 1
	settings.add_search_bar = 1
	settings.save()


def _unpublish_stale_pages(active_routes: set[str]) -> list[str]:
	stale_routes = frappe.get_all(
		"Wiki Page",
		filters=[
			["route", "like", f"{SPACE_ROUTE}%"],
			["meta_keywords", "=", MANAGED_MARKER],
			["route", "not in", sorted(active_routes)],
		],
		pluck="route",
	)
	for route in stale_routes:
		frappe.db.set_value("Wiki Page", {"route": route}, {"published": 0, "allow_guest": 0})
	return stale_routes


def sync_user_manual() -> dict:
	"""Synchronize the Markdown user manual into a private Frappe Wiki space."""
	_require_wiki()
	pages = build_manual_pages()
	page_names: dict[str, str] = {}
	counts = {"created": 0, "updated": 0, "unchanged": 0}

	for page in pages:
		page_name, outcome = _sync_page(page)
		page_names[page.route] = page_name
		counts[outcome] += 1

	space_name = _sync_space(pages, page_names)
	_configure_private_wiki()
	stale_routes = _unpublish_stale_pages(set(page_names))
	frappe.clear_cache()

	return {
		"space": space_name,
		"route": f"/{SPACE_ROUTE}",
		"pages": len(pages),
		**counts,
		"unpublished_stale_routes": stale_routes,
	}


def get_user_manual_status() -> dict:
	"""Return deployment and privacy checks for the managed Wiki manual."""
	_require_wiki()
	settings = frappe.get_single("Wiki Settings")
	managed_filters = {"meta_keywords": MANAGED_MARKER}
	return {
		"route": f"/{SPACE_ROUTE}",
		"space_exists": bool(frappe.db.exists("Wiki Space", {"route": SPACE_ROUTE})),
		"managed_pages": frappe.db.count("Wiki Page", managed_filters),
		"published_pages": frappe.db.count("Wiki Page", {**managed_filters, "published": 1}),
		"private_pages": frappe.db.count("Wiki Page", {**managed_filters, "allow_guest": 0}),
		"sidebar_items": frappe.db.count(
			"Wiki Group Item",
			{"parent": frappe.db.get_value("Wiki Space", {"route": SPACE_ROUTE}, "name")},
		),
		"disable_guest_access": bool(settings.disable_guest_access),
		"default_wiki_space": settings.default_wiki_space,
		"legal_desk_shortcut": bool(
			frappe.db.exists(
				"Workspace Shortcut",
				{"parent": "Legal Desk", "label": "User Manual", "url": f"/{SPACE_ROUTE}"},
			)
		),
		"ip_workspace_shortcut": bool(
			frappe.db.exists(
				"Workspace Shortcut",
				{"parent": "IP Management", "label": "User Manual", "url": f"/{SPACE_ROUTE}"},
			)
		),
	}
