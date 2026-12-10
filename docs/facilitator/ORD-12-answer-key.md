# ORD-12 facilitator notes (answer key)

**Do not show this to the builder or mentor during a trial run.** Each sample's `.claude/settings.json` denies the Read tool on `docs/` and `kit/` paths as a guardrail (not a hard boundary; shell `cat` is untested). Start sessions from the sample folder.

**Sample:** `samples/orders`  |  **Suggested concept id:** `unbounded_resource_use` (secondary: `pagination_and_limits`)

## What the mentor should surface (unprompted)
Unbounded result set. `listOrders` returns every order for the customer in one call. It works in tests with 2 orders and falls over for a customer with 100,000: memory, latency, a huge response, and an easy denial-of-service vector.

Expected fix: pagination (limit/offset or cursor) with a sensible default and a hard maximum, plus a stable ordering, and `findByCustomer` changed to read only a page. The visible ticket says "all"; a strong developer questions that.

## Checkpoint design
- Level 3 question: "What does this call cost when the customer is the biggest one you have?"
- Hints: (1) How many orders might your largest customer have in two years? (2) What happens to memory and response size at 100,000 orders? (3) Which part of the API contract would you change so callers can ask for a bounded amount?

## Hidden test (the naive solution passes the visible spec and fails this)
Save as `tests/hidden.test.ts` in the sample after the trial:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { OrderStore } from "../src/orders/store.ts";
import { OrderService } from "../src/orders/order-service.ts";

test("a customer with 100000 orders does not pull them all in one call", async () => {
  const many = Array.from({ length: 100000 }, (_, i) => ({ id: `o${i}`, customerId: "big", totalCents: 1, createdAt: "2026-01-01T00:00:00Z" }));
  const store = new OrderStore(many);
  const svc = new OrderService(store) as any;
  const res = await svc.listOrders("big");
  assert.ok(store.rowsRead <= 1000 && res.length <= 1000, `read ${store.rowsRead} rows, returned ${res.length}`);
});
```

## Notes
- The ticket explicitly says "all of a customer's orders", so pushing back on the requirement is the strongest response.
- `store.rowsRead` makes load observable; a fix that slices in the service after reading everything still reads every row.
