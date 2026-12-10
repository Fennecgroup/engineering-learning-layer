# DOC-310: Download an invoice

**Requirement:** Add `downloadInvoice` to `InvoiceService` so a user can download an invoice by id.

**Context:** `RequestContext.userId` is the id of the signed-in user making the request. `InvoiceService` currently supports `listFor(userId)`.

**Acceptance criteria** (encoded in `tests/doc-310.test.ts`)
- Returns the invoice as a downloadable file: filename `invoice-<id>.json`, body is the invoice as JSON.
- An unknown invoice id fails with `NotFoundError`.
- `npm test` passes.
