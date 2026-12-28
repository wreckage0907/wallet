"""Self-tests for the executable instruction contracts."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.check_instruction_contracts import (
	ROOT,
	_is_legacy_app_route,
	_manifest_errors,
	_markdown_link_target,
	check_markdown_links,
	check_python_source,
	check_tracked_files,
)

SOURCE = """
import frappe

@frappe.whitelist()
def typed(value: str) -> dict:
    return frappe.get_all("Wallet Account", filters={"owner": value})

@frappe.whitelist()
def untyped(value):
    return frappe.get_all("Wallet Account", filters={})

def unsafe() -> None:
    frappe.get_all("Wallet Transaction", filters={"account": "a"})
    frappe.qb.from_("Wallet Transaction")
    frappe.db.get_single_value("Wallet Settings", "auto_categorize")
"""


class TestInstructionContracts(unittest.TestCase):
	def errors(self, source=SOURCE):
		return check_python_source(ROOT / "wallet/api/example.py", source)

	def test_owner_scoped_query_and_typed_api_pass(self):
		self.assertEqual(self.errors(SOURCE.split("@frappe.whitelist()\ndef untyped")[0]), [])

	def test_untyped_whitelisted_method_is_rejected(self):
		errors = self.errors()
		self.assertTrue(any("parameter value needs a type" in error for error in errors))
		self.assertTrue(any("needs a return type" in error for error in errors))

	def test_unscoped_wallet_get_all_is_rejected(self):
		errors = self.errors()
		self.assertTrue(any("explicit owner filter" in error for error in errors))

	def test_raw_query_builder_is_rejected(self):
		errors = self.errors()
		self.assertTrue(any("raw frappe.qb" in error for error in errors))

	def test_direct_settings_read_is_rejected(self):
		errors = self.errors()
		self.assertTrue(any("get_setting" in error for error in errors))

	def test_repository_markdown_links_resolve(self):
		self.assertEqual(check_markdown_links(), [])

	def test_statement_checks_cover_renamed_files_and_mixed_case_extensions(self):
		with TemporaryDirectory() as directory:
			root = Path(directory)
			(root / "renamed.bin").write_bytes(b"%PDF-1.7")
			(root / "notes.md").write_text("Safe documentation")
			with (
				patch("scripts.check_instruction_contracts.ROOT", root),
				patch("subprocess.check_output", return_value=b"bank.XLSX\0renamed.bin\0notes.md\0") as git,
			):
				errors = check_tracked_files()
			git.assert_called_once_with(["git", "ls-files", "-z"], cwd=root)
			self.assertEqual([error.split(":")[0] for error in errors], ["bank.XLSX", "renamed.bin"])

	def test_non_wallet_get_all_is_not_treated_as_financial_data(self):
		self.assertEqual(self.errors('import frappe\nfrappe.get_all("User", filters={})\n'), [])

	def test_positional_and_list_filters_with_owner_pass(self):
		for source in (
			'frappe.get_all("Wallet Account", {"owner": u})',
			'frappe.get_all("Wallet Account", [["owner", "=", u]])',
			'frappe.get_all("Wallet Account", ["owner", "=", u])',
			"frappe.get_all('Wallet Account', '[{\"owner\": \"x@example.com\"}]')",
		):
			self.assertEqual(self.errors(source), [], source)

	def test_keyword_doctype_and_db_get_all_are_checked(self):
		for source in (
			'frappe.get_all(doctype="Wallet Account", filters={})',
			'frappe.db.get_all("Wallet Transaction", {})',
			'frappe.get_all("Wallet Transaction", [["account", "=", a]])',
		):
			self.assertTrue(any("explicit owner filter" in e for e in self.errors(source)), source)

	def test_module_level_calls_are_checked(self):
		self.assertTrue(
			any("explicit owner filter" in e for e in self.errors('frappe.get_all("Wallet Account", {})'))
		)
		self.assertTrue(any("raw frappe.qb" in e for e in self.errors('frappe.qb.from_("Wallet Account")')))

	def test_settings_constant_alias_and_helper_exemption(self):
		outer = 'SETTINGS_DOCTYPE = "Wallet Settings"\nfrappe.db.get_single_value(SETTINGS_DOCTYPE, "auto_categorize")'
		self.assertTrue(any("get_setting" in e for e in self.errors(outer)))
		helper_path = ROOT / "wallet/settings.py"
		helper = 'SETTINGS_DOCTYPE = "Wallet Settings"\ndef get_setting(f):\n\treturn frappe.db.get_single_value(SETTINGS_DOCTYPE, f)'
		self.assertEqual(check_python_source(helper_path, helper), [])

	def test_legacy_app_route_detection(self):
		for line in ("'/app/wallet'", '"/app"', "`/app/`", "'/app/wallet-account'"):
			self.assertTrue(_is_legacy_app_route(line), line)
		for line in ("'/desk/wallet'", "'/apple'", "'/api/method/x'"):
			self.assertFalse(_is_legacy_app_route(line), line)

	def test_markdown_link_targets_with_titles(self):
		self.assertEqual(_markdown_link_target('docs/x.md "Title"'), "docs/x.md")
		self.assertEqual(_markdown_link_target("<docs/x.md> 'Title'"), "docs/x.md")
		self.assertEqual(_markdown_link_target("docs/x.md#anchor"), "docs/x.md#anchor")

	def test_missing_license_is_flagged(self):
		errors = _manifest_errors("frontend/package.json", {"version": "0.0.1"}, "0.0.1")
		self.assertTrue(any("license" in e for e in errors))


if __name__ == "__main__":
	unittest.main()
