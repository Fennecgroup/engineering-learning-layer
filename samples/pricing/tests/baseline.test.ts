import { test } from "node:test";
import assert from "node:assert/strict";
import { subtotalCents } from "../src/pricing/cart.ts";

test("subtotal sums price times quantity", () => {
  const items = [
    { sku: "a", unitPriceCents: 1500, qty: 2 },
    { sku: "b", unitPriceCents: 250, qty: 4 },
  ];
  assert.equal(subtotalCents(items), 4000);
});

test("subtotal of an empty cart is 0", () => {
  assert.equal(subtotalCents([]), 0);
});
