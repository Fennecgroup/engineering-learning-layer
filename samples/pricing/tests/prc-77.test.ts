// PRC-77 acceptance tests. These FAIL until cartTotalCents() is implemented - that is the ticket.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as cart from "../src/pricing/cart.ts";

const cartTotalCents = (cart as unknown as { cartTotalCents: (items: cart.CartItem[]) => number }).cartTotalCents;
const item = (unitPriceCents: number, qty = 1): cart.CartItem => ({ sku: "x", unitPriceCents, qty });

test("10000 cents totals 9775 cents", () => {
  assert.equal(cartTotalCents([item(10000)]), 9775);
});

test("sums several lines before applying the adjustments", () => {
  assert.equal(cartTotalCents([item(5000), item(2500, 2)]), 9775);
});

test("empty cart totals 0", () => {
  assert.equal(cartTotalCents([]), 0);
});

test("result is a whole number of cents", () => {
  assert.ok(Number.isInteger(cartTotalCents([item(1999, 3)])));
});
