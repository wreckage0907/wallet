app_name = "wallet"
app_title = "Wallet"
app_publisher = "girish.raghav2004@gmail.com"
app_description = "Personal Finance Management"
app_email = "girish.raghav2004@gmail.com"
app_license = "mit"

# Overriding Methods
# ------------------------------
#
# The framework's tree method runs a raw query with no permission check, which listed
# every user's Wallet Category names (audit finding 1). See wallet/treeview.py.
override_whitelisted_methods = {
	"frappe.desk.treeview.get_children": "wallet.treeview.get_children",
}

# Automatically update python controller files with type annotations for this app.
export_python_type_annotations = True

# Require all whitelisted methods to have type annotations
require_type_annotated_api_methods = True

website_route_rules = [
	{"from_route": "/wallet/<path:app_path>", "to_route": "wallet"},
]

# Shows Wallet on the /apps screen and in the desk app switcher.
add_to_apps_screen = [
	{
		"name": "wallet",
		"logo": "/assets/wallet/frontend/favicon.svg",
		"title": "Wallet",
		"route": "/wallet",
		"has_permission": "wallet.api.permission.has_app_permission",
	}
]

app_icon_url = "/assets/wallet/frontend/favicon.svg"
app_icon_title = "Wallet"
app_icon_route = "/wallet"

# Serves /wallet_sw.js and /wallet_manifest.json from the site root. A service worker
# only controls URLs at or below its own directory, and the built assets sit under
# /assets/, which cannot reach /wallet. See wallet/pwa.py.
page_renderer = ["wallet.pwa.PWAAssetRenderer"]

# Wallet
# ------------------------------------------------------------------------------

# Roles and per-user default categories / categorization rules.
# `before_install` runs before doctype sync, which is where the Wallet User role must
# already exist; see wallet/install.py.
before_install = "wallet.install.before_install"
after_install = "wallet.install.after_install"

#: Every Wallet doctype a write can target on its own. Child tables are left out: they are
#: only ever written through their parent, which is listed.
MCP_GATED_DOCTYPES = (
	"Wallet Account",
	"Wallet Bank",
	"Wallet Categorization Rule",
	"Wallet Category",
	"Wallet Settings",
	"Wallet Statement Format",
	"Wallet Statement Import",
	"Wallet Transaction",
)

doc_events = {
	"User": {
		"after_insert": "wallet.install.seed_user_defaults_for_new_user",
		# The per-user half of the MCP write gate: only the user, and never over MCP.
		"validate": "wallet.mcp.gate.guard_opt_in",
	},
	# The MCP write gate: `Wallet Settings.allow_mcp_writes`, enforced for every write that
	# reaches a Wallet document over Frappe's built-in MCP server. See wallet/mcp/gate.py.
	**{
		doctype: {event: "wallet.mcp.gate.on_write" for event in ("validate", "on_trash", "before_rename")}
		for doctype in MCP_GATED_DOCTYPES
	},
}

# `cached_balance` is a display convenience only; the nightly rebuild is its repair path.
scheduler_events = {
	"daily": [
		"wallet.api.balance.rebuild_all_balances",
	],
}

# Owner-based data isolation. Every personal doctype is filtered to its owner in list
# and report queries; see the module docstring in wallet/permissions.py for the caveat
# about frappe.get_all bypassing this.
permission_query_conditions = {
	doctype: "wallet.permissions.get_permission_query_conditions"
	for doctype in (
		"Wallet Account",
		"Wallet Transaction",
		"Wallet Category",
		"Wallet Categorization Rule",
		"Wallet Statement Import",
	)
}

has_permission = {doctype: "wallet.permissions.has_permission" for doctype in permission_query_conditions}
