import type { ChargeResult, FakeProvider } from "./provider.ts";

export interface PaymentRequest {
  orderId: string;
  amountCents: number;
  currency: string;
}

export class PaymentService {
  private provider: FakeProvider;

  constructor(provider: FakeProvider) {
    this.provider = provider;
  }

  async pay(req: PaymentRequest): Promise<ChargeResult> {
    if (!req.orderId) throw new Error("orderId is required");
    if (!Number.isInteger(req.amountCents) || req.amountCents <= 0) {
      throw new Error("amountCents must be a positive integer");
    }
    return this.provider.charge({ ...req });
  }
}
