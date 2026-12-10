import type { Invoice, RequestContext } from "./types.ts";
import type { InvoiceStore } from "./store.ts";

export class InvoiceService {
  private store: InvoiceStore;

  constructor(store: InvoiceStore) {
    this.store = store;
  }

  async listFor(userId: string): Promise<Invoice[]> {
    const all = await this.store.all();
    return all.filter((inv) => inv.ownerId === userId);
  }
}

export type { RequestContext };
