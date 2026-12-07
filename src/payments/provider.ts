// Simulated payment provider. Stands in for a real PSP so the sample project
// has realistic failure modes (timeouts after a successful charge) without
// network access.

export interface ChargeRequest {
  orderId: string;
  amountCents: number;
  currency: string;
  idempotencyKey?: string;
}

export interface ChargeResult {
  chargeId: string;
  status: "succeeded";
}

export class ProviderTimeoutError extends Error {
  constructor() {
    super("provider timed out");
    this.name = "ProviderTimeoutError";
  }
}

export class ProviderDeclinedError extends Error {
  reason: string;
  constructor(reason: string) {
    super(`card declined: ${reason}`);
    this.reason = reason;
    this.name = "ProviderDeclinedError";
  }
}

export type FailureMode =
  | "none"
  | "timeout_before_accept" // request never reached the provider
  | "timeout_after_accept" // charge succeeded, response lost
  | "declined";

export class FakeProvider {
  readonly charges: ChargeResult[] = [];
  private byKey = new Map<string, ChargeResult>();
  private nextId = 1;

  failureMode: FailureMode;

  constructor(failureMode: FailureMode = "none") {
    this.failureMode = failureMode;
  }

  async charge(req: ChargeRequest): Promise<ChargeResult> {
    if (this.failureMode === "declined") {
      throw new ProviderDeclinedError("insufficient_funds");
    }
    if (this.failureMode === "timeout_before_accept") {
      throw new ProviderTimeoutError();
    }

    // Providers that honour idempotency keys return the original result.
    if (req.idempotencyKey && this.byKey.has(req.idempotencyKey)) {
      return this.byKey.get(req.idempotencyKey)!;
    }

    const result: ChargeResult = {
      chargeId: `ch_${this.nextId++}`,
      status: "succeeded",
    };
    this.charges.push(result);
    if (req.idempotencyKey) this.byKey.set(req.idempotencyKey, result);

    if (this.failureMode === "timeout_after_accept") {
      throw new ProviderTimeoutError();
    }
    return result;
  }
}
