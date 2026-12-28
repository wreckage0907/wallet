# Copyright (c) 2026, girish.raghav2004@gmail.com and contributors
# For license information, please see license.txt

"""List Wallet tree nodes in title order for Desk.

Frappe's own tree endpoint checks permissions on supported versions. Only the
Wallet Category view needs this ordering, so leave the global endpoint alone.
"""

import frappe
from frappe.desk import treeview

from wallet.permissions import OWNED_DOCTYPES


@frappe.whitelist(methods=["GET", "POST"])
def get_children(
	doctype: str,
	parent: str = "",
	include_disabled: str | int | bool = False,
	**filters: object,
) -> list[dict]:
	if doctype not in OWNED_DOCTYPES:
		return treeview.get_children(doctype, parent, include_disabled, **filters)

	if isinstance(include_disabled, str):
		include_disabled = frappe.sbool(include_disabled)

	meta = frappe.get_meta(doctype)
	parent_field = meta.get("nsm_parent_field") or "parent_" + frappe.scrub(doctype)
	title_field = meta.get("title_field") or "name"

	list_filters = {parent_field: parent or ("is", "not set")}
	if meta.has_field("disabled") and not include_disabled:
		list_filters["disabled"] = 0

	return frappe.get_list(
		doctype,
		fields=["name as value", f"{title_field} as title", "is_group as expandable"],
		filters=list_filters,
		order_by=f"{title_field} asc",
	)
