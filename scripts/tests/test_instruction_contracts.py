"""Self-tests for the executable instruction contracts."""

import unittest
from pathlib import Path

from scripts.check_instruction_contracts import ROOT, check_markdown_links, check_python_source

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

	def test_non_wallet_get_all_is_not_treated_as_financial_data(self):
		self.assertEqual(self.errors('import frappe\nfrappe.get_all("User", filters={})\n'), [])


if __name__ == "__main__":
	unittest.main()
