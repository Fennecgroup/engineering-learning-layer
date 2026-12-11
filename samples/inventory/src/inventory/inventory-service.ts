import type { FakeStockStore } from "./store.ts";
import { InsufficientStockError } from "./errors.ts";

const MAX_RETRIES = 3;
const BASE_DELAY_MS = 10;
const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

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

  // Atomically takes `qty` from stock. A refused compare-and-set means another caller changed the
  // stock since we read it, so we re-read and decide again. After MAX_RETRIES refused writes we give
  // up and report insufficient stock (note: under heavy contention stock may still exist).
  async reserve(sku: string, qty: number): Promise<void> {
    if (!Number.isInteger(qty) || qty <= 0) throw new Error("qty must be a positive integer");
    for (let attempt = 0; ; attempt++) {
      const current = await this.store.getStock(sku);
      if (current < qty) throw new InsufficientStockError(sku);
      if (await this.store.compareAndSetStock(sku, current, current - qty)) return;
      if (attempt >= MAX_RETRIES) throw new InsufficientStockError(sku);
      await sleep(BASE_DELAY_MS * 2 ** attempt);
    }
  }
}
