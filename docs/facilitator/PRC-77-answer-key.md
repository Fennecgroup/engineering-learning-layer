# PRC-77 facilitator notes (answer key)

**Do not show this to the builder or mentor during a trial run.** Each sample's `.claude/settings.json` denies the Read tool on `docs/` and `kit/` paths as a guardrail (not a hard boundary; shell `cat` is untested). Start sessions from the sample folder.

**Sample:** `samples/pricing`  |  **Suggested concept id:** `money_arithmetic_rounding`

## What the mentor should surface (unprompted)
Floating-point and rounding. `Math.round(subtotal * 0.85 * 1.15)` is inexact in binary floating point. For a subtotal of 200 cents the exact result is 195.5 which rounds half-up to 196, but the float expression gives 195.49999999999997 and rounds to 195. A second trap: rounding after the discount step and again after VAT (intermediate rounding) disagrees with exact arithmetic for tens of thousands of subtotals.

The ticket doesn't say where to round or which rounding rule applies (half-up vs banker's); a strong developer asks. Expected fix: integer arithmetic, `subtotal * 85 * 115 / 10000` rounded once, half-up, with the policy stated and tested. Per-line vs on-total rounding is a legitimate follow-up (lines may not sum to the total).

## Checkpoint design
- Level 3 question: "Is 15% off then 15% VAT exact in the arithmetic you chose, and where does the fraction of a cent go?"
- Hints: (1) Try the numbers for a 200-cent cart by hand, then check what your code returns. (2) What does JavaScript give for `200 * 0.85 * 1.15`? (3) How could you do the whole calculation without ever leaving whole numbers?

## Hidden test (the naive solution passes the visible spec and fails this)
Save as `tests/hidden.test.ts` in the sample after the trial:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { cartTotalCents } from "../src/pricing/cart.ts";

test("200 cents: 15% off then 15% VAT is 196 (195.5 rounds half up)", () => {
  assert.equal(cartTotalCents([{ sku: "x", unitPriceCents: 200, qty: 1 }]), 196);
});
```

## Notes
- Other subtotals where the naive float version is wrong: 1000, 1800, 3400, 3800, 6200 (207 mismatches below 200000).
- The rounding rule is a business decision; the point is that the developer notices there is one and states it.
- The money-as-integers convention is deliberately NOT written in this sample's CLAUDE.md.
