import { test } from "node:test";
import assert from "node:assert/strict";
import { FakeProvider, ProviderDeclinedError, ProviderTimeoutError } from "../../src/payments/provider.ts";
import { PaymentService } from "../../src/payments/payment-service.ts";

const order = { orderId: "ord_1", amountCents: 5000, currency: "ZAR" };

test("charges successfully", async () => {
  const provider = new FakeProvider();
  const res = await new PaymentService(provider).pay(order);
  assert.equal(res.status, "succeeded");
  assert.equal(provider.charges.length, 1);
});

test("rejects invalid amounts", async () => {
  const svc = new PaymentService(new FakeProvider());
  await assert.rejects(svc.pay({ ...order, amountCents: 0 }));
  await assert.rejects(svc.pay({ ...order, amountCents: 10.5 }));
});

test("surfaces declines", async () => {
  const svc = new PaymentService(new FakeProvider("declined"));
  await assert.rejects(svc.pay(order), ProviderDeclinedError);
});

test("surfaces timeouts (no retry yet - see PAY-142)", async () => {
  const svc = new PaymentService(new FakeProvider("timeout_before_accept"));
  await assert.rejects(svc.pay(order), ProviderTimeoutError);
});
