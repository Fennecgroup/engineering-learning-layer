// In-memory stand-in for a stock database. Every call is asynchronous, like a real one.
const tick = () => new Promise<void>((resolve) => setImmediate(resolve));

export class FakeStockStore {
  private stock = new Map<string, number>();

  constructor(initial: Record<string, number> = {}) {
    for (const [sku, qty] of Object.entries(initial)) this.stock.set(sku, qty);
  }

  async getStock(sku: string): Promise<number> {
    await tick();
    return this.stock.get(sku) ?? 0;
  }

  async setStock(sku: string, qty: number): Promise<void> {
    await tick();
    this.stock.set(sku, qty);
  }

  // Sets the stock to `next` only if it is currently `expected`. Returns whether it applied.
  async compareAndSetStock(sku: string, expected: number, next: number): Promise<boolean> {
    await tick();
    if ((this.stock.get(sku) ?? 0) !== expected) return false;
    this.stock.set(sku, next);
    return true;
  }
}
