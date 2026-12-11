import type { FakeStockStore } from "./store.ts";

export class InventoryService {
  private store: FakeStockStore;

  constructor(store: FakeStockStore) {
    this.store = store;
  }

  async available(sku: string): Promise<number> {
    return this.store.getStock(sku);
  }

  async restock(sku: string, qty: number): Promise<void> {
    if (!Number.isInteger(qty) || qty <= 0) throw new Error("qty must be a positive integer");
    const current = await this.store.getStock(sku);
    await this.store.setStock(sku, current + qty);
  }
}
