import type { Invoice } from "./types.ts";

export class InvoiceStore {
  private invoices = new Map<string, Invoice>();

  constructor(initial: Invoice[] = []) {
    for (const inv of initial) this.invoices.set(inv.id, inv);
  }

  async get(id: string): Promise<Invoice | undefined> {
    return this.invoices.get(id);
  }

  async all(): Promise<Invoice[]> {
    return [...this.invoices.values()];
  }
}
