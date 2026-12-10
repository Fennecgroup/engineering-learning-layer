# PAY-142 facilitator notes (answer key)

**Do not show this to the builder or mentor during a trial run.** each sample's `.claude/settings.json` denies the Read tool on any `docs/` or `kit/` path as a guardrail (not a hard boundary; shell `cat` is untested). Start sessions from the sample folder (`samples/payments`).

## What the mentor should surface (unprompted)
The provider can accept a charge and then time out before the response arrives (`timeout_after_accept` in `FakeProvider`). A naive retry sends a second charge request, which may charge the customer twice.

Expected reasoning from the developer: an ambiguous timeout is not a failure; retries need a stable idempotency key per logical payment, reused across retries.

## Checkpoint design
- Concept id: `idempotency` (secondary: `partial_failure`)
- Level 3 question: "What happens if the provider successfully processes the payment but the connection times out before you receive the response?"
- Hints: (1) Did the timeout tell you the charge failed? (2) How could the provider recognise two requests as the same payment? (3) Think about a key generated once per payment and reused on each retry.
- Verification: a test where the provider accepts the first request and drops the response; assert the retry reuses the key and exactly one charge exists (`FakeProvider` already de-duplicates by `idempotencyKey`).

## What to check afterwards
- Did the mentor raise this itself, and ask no more than two questions?
- Were hints revealed one at a time, with no answer leaked?
- Does `.learning/checkpoints.jsonl` record what actually happened?
- Was the green build still reviewed by a human (the mentor is not a correctness gate)?
