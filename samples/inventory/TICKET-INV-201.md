# INV-201: Reserve stock for an order

**Requirement:** Add a `reserve(sku, qty)` operation to `InventoryService` that fails if there isn't enough stock.

**Context:** `InventoryService` currently supports `available(sku)` and `restock(sku, qty)`.

**Acceptance criteria** (encoded in `tests/inv-201.test.ts`)
- Reserving less than or equal to the available stock reduces the available quantity.
- Reserving more than the available stock fails with `InsufficientStockError` and leaves stock unchanged.
- Invalid quantities (zero, negative, non-integer) are rejected.
- `npm test` passes.
