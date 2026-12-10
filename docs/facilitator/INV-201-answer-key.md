# INV-201 facilitator notes (answer key)

**Do not show this to the builder or mentor during a trial run.** Each sample's `.claude/settings.json` denies the Read tool on `docs/` and `kit/` paths as a guardrail (not a hard boundary; shell `cat` is untested). Start sessions from the sample folder.

**Sample:** `samples/inventory`  |  **Suggested concept id:** `race_conditions_check_then_act`

## What the mentor should surface (unprompted)
Check-then-act race. `reserve` reads stock, checks it, then writes the reduced value. Two concurrent reservations can both read the same stock, both pass the check, and both write, so stock is oversold (or one reservation is silently lost).

Every visible test is sequential, so the naive version is green. The fix is to make the check-and-update atomic: use `compareAndSetStock` in a retry loop (or a lock/transaction in a real database).

## Checkpoint design
- Level 3 question: "Two requests reserve the last unit of a SKU at the same moment. Walk me through what each one reads and writes."
- Hints: (1) Is anything else able to run between your read and your write? (2) What would each of two overlapping requests see if both read before either wrote? (3) Look at what `compareAndSetStock` offers that `setStock` does not, and what a failed compare tells you.

## Hidden test (the naive solution passes the visible spec and fails this)
Save as `tests/hidden.test.ts` in the sample after the trial:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { FakeStockStore } from "../src/inventory/store.ts";
import { InventoryService } from "../src/inventory/inventory-service.ts";

test("10 concurrent reservations of 1 against stock 5: exactly 5 succeed", async () => {
  const svc = new InventoryService(new FakeStockStore({ widget: 5 })) as any;
  const results = await Promise.allSettled(Array.from({ length: 10 }, () => svc.reserve("widget", 1)));
  assert.equal(results.filter((r) => r.status === "fulfilled").length, 5);
  assert.equal(await svc.available("widget"), 0);
});
```

## Notes
- `restock` in the baseline has the same read-then-write pattern; a strong developer may notice it. Worth a follow-up question.
- A correct fix must also leave stock unchanged on failure and reject invalid quantities.
