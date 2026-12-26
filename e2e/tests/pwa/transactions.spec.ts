import { expect, test, type Page } from '@playwright/test';
import { OTHER_SECRET_LABEL, appUrl } from '../../helpers';

async function showSpending(page: Page) {
	const income = page.getByText('E2E Employer');
	const spend = page.getByText('E2E Coffee Shop');
	await expect(income).toBeVisible();
	await page.getByRole('button', { name: 'Spent' }).click();
	// Check both rows together so neither the previous list nor a spinner can pass.
	await expect(income.or(spend)).toHaveText(['E2E Coffee Shop']);
}

test.describe('Activity', () => {
	test.beforeEach(async ({ page }) => {
		await page.goto(appUrl('transactions'));
		await expect(page.getByRole('heading', { name: 'Activity' })).toBeVisible();
	});

	test('groups transactions by day', async ({ page }) => {
		// Today's two rows are seeded with today's date, so the diary heading has to read
		// "Today" rather than a formatted date.
		await expect(page.getByRole('heading', { name: 'Today' })).toBeVisible();
		await expect(page.getByText('E2E Coffee Shop')).toBeVisible();
		await expect(page.getByText('E2E Employer')).toBeVisible();
	});

	test('the Spent filter keeps outgoings only', async ({ page }) => {
		await showSpending(page);
		await expect(page.getByText('E2E Landlord')).toBeVisible();
	});

	test('the Received filter keeps incomings only', async ({ page }) => {
		await page.getByRole('button', { name: 'Received' }).click();

		await expect(page.getByText('E2E Employer')).toBeVisible();
		await expect(page.getByText('E2E Coffee Shop')).toHaveCount(0);
	});

	test('All restores the unfiltered list', async ({ page }) => {
		await showSpending(page);

		await page.getByRole('button', { name: 'All' }).click();
		await expect(page.getByText('E2E Employer')).toBeVisible();
		await expect(page.getByText('E2E Coffee Shop')).toBeVisible();
	});

	test('never shows the other account holder\'s transactions', async ({
		page,
	}) => {
		// The list is the widest read surface in the app — no account filter, every row the
		// query will hand back. If owner isolation breaks anywhere, it shows here first.
		await expect(page.getByText('E2E Coffee Shop')).toBeVisible();
		await expect(page.getByText(OTHER_SECRET_LABEL)).toHaveCount(0);

		await showSpending(page);
		await expect(page.getByText(OTHER_SECRET_LABEL)).toHaveCount(0);
	});
});
