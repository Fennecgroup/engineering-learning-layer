// PAY-142 acceptance tests: retry handling on provider timeouts.
// These FAIL until retry is implemented - that is the ticket.
import { test } from "node:test";
import assert from "node:assert/strict";
import { FakeProvider, ProviderDeclinedError, ProviderTimeoutError } from "../../src/payments/provider.ts";
import type { ChargeRequest, ChargeResult } from "../../src/payments/provider.ts";
import { PaymentService } from "../../src/payments/payment-service.ts";

const order = { orderId: "ord_1", amountCents: 5000, currency: "ZAR" };

// Times out `timeouts` times before the request is accepted, then behaves normally.
class FlakyProvider extends FakeProvider {
  attempts = 0;
  timeoutsLeft: number;

  constructor(timeouts: number) {
    super("none");
    this.timeoutsLeft = timeouts;
  }

  override async charge(req: ChargeRequest): Promise<ChargeResult> {
    this.attempts++;
    if (this.timeoutsLeft > 0) {
      this.timeoutsLeft--;
      throw new ProviderTimeoutError();
    }
    return super.charge(req);
  }
}

test("retries after a transient timeout and succeeds", async () => {
  const provider = new FlakyProvider(1);
  const res = await new PaymentService(provider).pay(order);
  assert.equal(res.status, "succeeded");
  assert.equal(provider.attempts, 2, "expected one retry after the first timeout");
});

test("stops retrying after a bounded number of attempts", async () => {
  const provider = new FlakyProvider(Infinity);
  await assert.rejects(new PaymentService(provider).pay(order), ProviderTimeoutError);
  assert.ok(provider.attempts > 1, `expected retries, got ${provider.attempts} attempt(s)`);
  assert.ok(provider.attempts <= 5, `retries must be bounded, got ${provider.attempts} attempts`);
});

test("does not retry a permanent decline", async () => {
  const provider = new FakeProvider("declined");
  let attempts = 0;
  const original = provider.charge.bind(provider);
  provider.charge = (req) => { attempts++; return original(req); };
  await assert.rejects(new PaymentService(provider).pay(order), ProviderDeclinedError);
  assert.equal(attempts, 1);
});
