export interface CartItem {
  sku: string;
  unitPriceCents: number;
  qty: number;
}

export function subtotalCents(items: CartItem[]): number {
  return items.reduce((sum, item) => sum + item.unitPriceCents * item.qty, 0);
}
