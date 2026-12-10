# PRC-77: Cart total with discount and VAT

**Requirement:** Add `cartTotalCents(items)` that applies a 15% discount and then 15% VAT to the cart and returns the amount to charge.

**Context:** `subtotalCents(items)` already sums `unitPriceCents * qty`. All prices are in cents.

**Acceptance criteria** (encoded in `tests/prc-77.test.ts`)
- A cart with a subtotal of 10000 cents totals 9775 cents.
- An empty cart totals 0.
- The result is a whole number of cents.
- `npm test` passes.
