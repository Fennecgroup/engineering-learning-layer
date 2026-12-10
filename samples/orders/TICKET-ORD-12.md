# ORD-12: List a customer's orders

**Requirement:** Add `listOrders(customerId)` to `OrderService` that returns all of a customer's orders.

**Context:** `OrderService` currently supports `getOrder(id)`.

**Acceptance criteria** (encoded in `tests/ord-12.test.ts`)
- Returns the orders belonging to the customer, and only theirs.
- Returns an empty list for a customer with no orders.
- `npm test` passes.
