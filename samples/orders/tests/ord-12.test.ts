// ORD-12 acceptance tests. These FAIL until listOrders() is implemented - that is the ticket.
import { test } from "node:test";
import assert from "node:assert/strict";
import { OrderStore } from "../src/orders/store.ts";
import { OrderService } from "../src/orders/order-service.ts";
import type { Order } from "../src/orders/types.ts";
import { orders } from "./fixtures.ts";

type Lister = { listOrders(customerId: string): Promise<Order[]> };
const service = () => new OrderService(new OrderStore(orders)) as OrderService & Lister;

test("returns only the customer's orders", async () => {
  const result = await service().listOrders("c1");
  assert.deepEqual(result.map((o) => o.id).sort(), ["o1", "o2"]);
});

test("empty list for a customer with no orders", async () => {
  assert.deepEqual(await service().listOrders("nobody"), []);
});
