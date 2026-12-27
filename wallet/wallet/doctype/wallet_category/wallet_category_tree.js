// Copyright (c) 2026, girish.raghav2004@gmail.com and contributors
// For license information, please see license.txt

// Sort categories by their display names instead of their document IDs.
frappe.treeview_settings["Wallet Category"] = {
	get_tree_nodes: "wallet.treeview.get_children",
};
