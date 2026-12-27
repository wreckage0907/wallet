import { expect, test } from '@playwright/test';
import { MONTH_IN, NET_WORTH, appUrl, callGet, callPost, deleteDoc, money } from '../../helpers';

test('USD stays separate on the dashboard, account detail and mixed-currency activity', async ({
	page,
	request,
}) => {
	const { as_on: today } = await callGet<{ as_on: string }>(request, 'wallet.api.balance.get_overview');
	const account = await callPost<{ name: string }>(request, 'frappe.client.insert', {
		doc: {
			doctype: 'Wallet Account',
			account_name: 'E2E Dollars',
			account_type: 'Savings',
			opening_balance: 100,
			opening_date: today,
			currency: 'USD',
		},
	});
	let transaction: string | undefined;
	try {
		const result = await callPost<{ transaction: { id: string } }>(
			request,
			'wallet.api.transaction_api.create_transaction',
			{ account: account.name, posting_date: today, direction: 'In', amount: 23, description: 'E2E USD deposit' },
		);
		transaction = result.transaction.id;

		await page.goto(appUrl());
		await expect(page.getByText(money(NET_WORTH), { exact: true })).toBeVisible();
		await expect(page.getByText(money(MONTH_IN, { compact: true }), { exact: true })).toBeVisible();
		await expect(page.getByText('+$23.00', { exact: true })).toBeVisible();
		const card = page.getByRole('link', { name: /E2E Dollars/ });
		await expect(card).toContainText('$123.00');
		await card.click();

		await expect(page.getByRole('heading', { name: 'E2E Dollars' })).toBeVisible();
		await expect(page.getByText('$123.00', { exact: true })).toBeVisible();
		await expect(page.getByText('$23', { exact: true })).toBeVisible();
		await expect(page.getByText('+$23.00', { exact: true })).toBeVisible();

		await page.goto(appUrl('transactions'));
		const day = page.locator('section').filter({ hasText: 'E2E USD deposit' });
		await expect(day.getByText('+$23.00', { exact: true })).toBeVisible();
		await expect(day.getByText('$23', { exact: true })).toBeVisible();
		await page.getByRole('button', { name: 'Received' }).click();
		await expect(day.getByText(money(MONTH_IN, { compact: true }), { exact: true })).toBeVisible();
		await expect(day.getByText('$23', { exact: true })).toBeVisible();

		// Closed accounts leave the dashboard, but a saved link still opens their history.
		await callPost(request, 'frappe.client.set_value', {
			doctype: 'Wallet Account', name: account.name, fieldname: 'disabled', value: 1,
		});
		await page.goto(appUrl('accounts', account.name));
		await expect(page.getByRole('heading', { name: 'E2E Dollars' })).toBeVisible();
		await expect(page.getByText('$123.00', { exact: true })).toBeVisible();
		await expect(page.getByText('+$23.00', { exact: true })).toBeVisible();
		await expect(page.getByText('Closed account', { exact: true })).toBeVisible();
	} finally {
		if (transaction) await deleteDoc(request, 'Wallet Transaction', transaction);
		await deleteDoc(request, 'Wallet Account', account.name);
	}
});
