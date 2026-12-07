# PAY-142: Add retry handling to the payment provider integration

**Requirement:** Add retry handling to the payment provider integration when the provider times out.

**Context:** `PaymentService.pay()` calls the provider once and surfaces any timeout as an error.

**Acceptance criteria** (encoded in `tests/payments/retry.test.ts`)
- A transient timeout is retried and the payment then succeeds.
- Retries are bounded. After the limit, the timeout error is surfaced.
- Permanent declines are not retried.
- `npm test` passes.
