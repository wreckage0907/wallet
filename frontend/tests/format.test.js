import assert from "node:assert/strict";
import test from "node:test";

import {
	currencySymbol,
	isoDate,
	money,
	moneyAbs,
	monthRange,
	relativeDay,
	signed,
} from "../src/lib/format.js";

test("account currencies change the symbol but keep lakh and crore grouping", () => {
	assert.equal(money("12345678.5"), "₹1,23,45,678.50");
	assert.equal(money("12345678.5", { currency: "USD" }), "$1,23,45,678.50");
	assert.equal(currencySymbol("USD"), "$");
	assert.equal(currencySymbol(""), "₹");
});

test("compact dashboard totals round to whole rupees without changing precise balances", () => {
	assert.equal(money(-99999.5, { compact: true }), "-₹1,00,000");
	assert.equal(money(-99999.5), "-₹99,999.50");
});

test("signed amounts show one direction marker and leave zero unsigned", () => {
	assert.equal(moneyAbs("-5200.25"), "₹5,200.25");
	assert.equal(signed("-5200.25"), "−₹5,200.25");
	assert.equal(signed(5200.25, { currency: "USD" }), "+$5,200.25");
	assert.equal(signed(0), "₹0.00");
});

test("posting dates and activity headings follow local midnight across New Year", (t) => {
	t.mock.timers.enable({ apis: ["Date"], now: new Date("2025-01-01T00:15:00+05:30") });

	assert.equal(isoDate(), "2025-01-01");
	assert.equal(relativeDay("2025-01-01"), "Today");
	assert.equal(relativeDay("2024-12-31"), "Yesterday");
	assert.equal(relativeDay("2024-12-30"), "30 Dec 2024");
});

test("the previous cashflow month includes leap day even when today is the 31st", (t) => {
	t.mock.timers.enable({ apis: ["Date"], now: new Date(2024, 2, 31) });

	assert.deepEqual(monthRange(-1), {
		from: "2024-02-01",
		to: "2024-02-29",
		label: "February",
	});
});
