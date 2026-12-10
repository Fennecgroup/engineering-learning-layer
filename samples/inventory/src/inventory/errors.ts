export class InsufficientStockError extends Error {
  constructor(sku: string) {
    super(`insufficient stock for ${sku}`);
    this.name = "InsufficientStockError";
  }
}
