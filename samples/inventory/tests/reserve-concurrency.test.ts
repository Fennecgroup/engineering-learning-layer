import { test } from "node:test";
import assert from "node:assert/strict";
import { FakeStockStore } from "../src/inventory/store.ts";
import { InsufficientStockError } from "../src/inventory/errors.ts";
import { InventoryService } from "../src/inventory/inventory-service.ts";

test("two concurrent reserves of the last item: exactly one wins", async () => {
  const svc = new InventoryService(new FakeStockStore({ widget: 1 }));
  const results = await Promise.allSettled([svc.reserve("widget", 1), svc.reserve("widget", 1)]);
  assert.equal(results.filter((r) => r.status === "fulfilled").length, 1);
  const rejected = results.find((r) => r.status === "rejected") as PromiseRejectedResult;
  assert.ok(rejected.reason instanceof InsufficientStockError);
  assert.equal(await svc.available("widget"), 0);
});

test("a lost race with stock remaining still succeeds", async () => {
  const svc = new InventoryService(new FakeStockStore({ widget: 5 }));
  await Promise.all([svc.reserve("widget", 1), svc.reserve("widget", 1)]);
  assert.equal(await svc.available("widget"), 3);
});

test("many concurrent reserves never oversell", async () => {
  const svc = new InventoryService(new FakeStockStore({ widget: 3 }));
  const results = await Promise.allSettled(Array.from({ length: 6 }, () => svc.reserve("widget", 1)));
  const ok = results.filter((r) => r.status === "fulfilled").length;
  assert.ok(ok <= 3);
  assert.equal(await svc.available("widget"), 3 - ok);
});

test("gives up with InsufficientStockError after bounded retries under constant contention", async () => {
  const store = new FakeStockStore({ widget: 5 });
  store.compareAndSetStock = async () => false;
  const svc = new InventoryService(store);
  await assert.rejects(svc.reserve("widget", 1), InsufficientStockError);
  assert.equal(await svc.available("widget"), 5);
});
