// INV-201 acceptance tests. These FAIL until reserve() is implemented - that is the ticket.
import { test } from "node:test";
import assert from "node:assert/strict";
import { FakeStockStore } from "../src/inventory/store.ts";
import { InsufficientStockError } from "../src/inventory/errors.ts";
import { InventoryService } from "../src/inventory/inventory-service.ts";

function setup(stock: number) {
  const svc = new InventoryService(new FakeStockStore({ widget: stock }));
  return svc as InventoryService & { reserve(sku: string, qty: number): Promise<void> };
}

test("reserving within stock reduces availability", async () => {
  const svc = setup(5);
  await svc.reserve("widget", 2);
  assert.equal(await svc.available("widget"), 3);
});

test("reserving more than available fails and leaves stock unchanged", async () => {
  const svc = setup(2);
  await assert.rejects(svc.reserve("widget", 3), InsufficientStockError);
  assert.equal(await svc.available("widget"), 2);
});

test("rejects invalid quantities", async () => {
  const svc = setup(5);
  await assert.rejects(svc.reserve("widget", 0));
  await assert.rejects(svc.reserve("widget", -1));
  await assert.rejects(svc.reserve("widget", 1.5));
});
