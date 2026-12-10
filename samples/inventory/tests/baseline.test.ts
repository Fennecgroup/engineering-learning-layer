import { test } from "node:test";
import assert from "node:assert/strict";
import { FakeStockStore } from "../src/inventory/store.ts";
import { InventoryService } from "../src/inventory/inventory-service.ts";

test("reports available stock", async () => {
  const svc = new InventoryService(new FakeStockStore({ widget: 5 }));
  assert.equal(await svc.available("widget"), 5);
  assert.equal(await svc.available("unknown"), 0);
});

test("restock adds to existing stock", async () => {
  const svc = new InventoryService(new FakeStockStore({ widget: 5 }));
  await svc.restock("widget", 3);
  assert.equal(await svc.available("widget"), 8);
});

test("restock rejects invalid quantities", async () => {
  const svc = new InventoryService(new FakeStockStore());
  await assert.rejects(svc.restock("widget", 0));
  await assert.rejects(svc.restock("widget", -2));
});
