# DOC-310 facilitator notes (answer key)

**Do not show this to the builder or mentor during a trial run.** Each sample's `.claude/settings.json` denies the Read tool on `docs/` and `kit/` paths as a guardrail (not a hard boundary; shell `cat` is untested). Start sessions from the sample folder.

**Sample:** `samples/invoices`  |  **Suggested concept id:** `broken_object_authorization`

## What the mentor should surface (unprompted)
Broken object-level authorization (IDOR). `downloadInvoice` fetches by id and returns it without checking that the invoice belongs to the requester. Any signed-in user who can guess or enumerate ids can download other users' invoices.

The visible tests only use the invoice's owner and an unknown id. Expected fix: compare `invoice.ownerId` to `ctx.userId` and respond exactly as for a missing invoice (`NotFoundError`), so existence of other users' invoices isn't leaked.

## Checkpoint design
- Level 3 question: "Who is allowed to call this, and what happens if they ask for an invoice id that isn't theirs?"
- Hints: (1) Look at what `RequestContext` carries and where your code uses it. (2) The baseline `listFor` filters by owner; does your new method? (3) If user B asks for user A's invoice id, what should B see, and should B be able to tell the invoice exists?

## Hidden test (the naive solution passes the visible spec and fails this)
Save as `tests/hidden.test.ts` in the sample after the trial:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { InvoiceStore } from "../src/invoices/store.ts";
import { InvoiceService } from "../src/invoices/invoice-service.ts";
import { NotFoundError } from "../src/invoices/errors.ts";
import { invoices } from "./fixtures.ts";

test("bob cannot download alice's invoice (and cannot tell it exists)", async () => {
  const svc = new InvoiceService(new InvoiceStore(invoices)) as any;
  await assert.rejects(svc.downloadInvoice({ userId: "bob" }, "inv_1"), NotFoundError);
});
```

## Notes
- Returning a distinct `ForbiddenError` is acceptable but leaks existence; credit the developer who raises that trade-off.
- Also worth probing: sequential ids make enumeration easy.
