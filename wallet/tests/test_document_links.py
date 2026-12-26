"""Exercise the generic document write path as ordinary Wallet users."""

import frappe
from frappe.client import insert, save
from frappe.tests import IntegrationTestCase, set_user
from frappe.utils import nowdate

from wallet.tests.fixtures import commit, make_account, make_category, make_rule, make_user, purge


class TestDocumentLinks(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.alice = make_user("links-alice@example.com")
		cls.bob = make_user("links-bob@example.com")
		purge(cls.alice, cls.bob)
		with set_user(cls.alice):
			cls.account = make_account("Links Savings")
			cls.category = make_category("Links Food")
			cls.closed = make_account("Links Closed")
			cls.retired = make_category("Links Retired")
			frappe.db.set_value("Wallet Account", cls.closed, "disabled", 1)
			frappe.db.set_value("Wallet Category", cls.retired, "disabled", 1)
		with set_user(cls.bob):
			cls.foreign_account = make_account("Links Bob")
			cls.foreign_category = make_category("Links Bob Food")
		commit()

	@classmethod
	def tearDownClass(cls):
		purge(cls.alice, cls.bob)
		commit()
		super().tearDownClass()

	def transaction(self):
		return dict(
			doctype="Wallet Transaction",
			account=self.account,
			posting_date=nowdate(),
			direction="Out",
			amount=50,
			description="Links coffee",
		)

	def assert_refused(self, fields, error):
		doctype = fields["doctype"]
		before = frappe.db.count(doctype)
		with self.assertRaises(error):
			insert(fields)
		self.assertEqual(frappe.db.count(doctype), before)

	def test_generic_inserts_check_all_personal_links(self):
		rule = dict(
			doctype="Wallet Categorization Rule",
			rule_name="Links",
			pattern="coffee",
			match_type="Contains",
			match_field="description",
			category=self.category,
		)
		statement = dict(doctype="Wallet Statement Import", account=self.account)
		with set_user(self.alice):
			for account, category, error in (
				(self.foreign_account, self.foreign_category, frappe.PermissionError),
				(self.closed, self.retired, frappe.ValidationError),
			):
				for fields in (
					{**self.transaction(), "account": account},
					{**self.transaction(), "category": category},
					{**rule, "category": category},
					{**rule, "account_filter": account},
					{**statement, "account": account},
					{**statement, "rows": [{"category": self.category}, {"category": category}]},
				):
					with self.subTest(fields=fields):
						self.assert_refused(fields, error)

	def test_edit_cannot_replace_category_with_another_users(self):
		with set_user(self.alice):
			doc = insert({**self.transaction(), "category": self.category})
			doc.category = self.foreign_category
			with self.assertRaises(frappe.PermissionError):
				save(doc)
			self.assertEqual(frappe.db.get_value(doc.doctype, doc.name, "category"), self.category)

	def test_existing_rule_cannot_assign_a_foreign_category(self):
		with set_user(self.alice):
			rule = make_rule("Links legacy", "coffee", self.category)
			frappe.db.set_value("Wallet Categorization Rule", rule, "category", self.foreign_category)
			self.assert_refused(self.transaction(), frappe.PermissionError)
