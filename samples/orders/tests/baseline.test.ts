import { test } from "node:test";
import assert from "node:assert/strict";
import { OrderStore } from "../src/orders/store.ts";
import { OrderService } from "../src/orders/order-service.ts";
import { orders } from "./fixtures.ts";

test("gets an order by id", async () => {
  const svc = new OrderService(new OrderStore(orders));
  assert.equal((await svc.getOrder("o2"))?.totalCents, 2500);
});

test("unknown order is undefined", async () => {
  const svc = new OrderService(new OrderStore(orders));
  assert.equal(await svc.getOrder("nope"), undefined);
});
