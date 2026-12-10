import type { Order } from "../src/orders/types.ts";

export const orders: Order[] = [
  { id: "o1", customerId: "c1", totalCents: 1000, createdAt: "2026-01-01T10:00:00Z" },
  { id: "o2", customerId: "c1", totalCents: 2500, createdAt: "2026-01-02T10:00:00Z" },
  { id: "o3", customerId: "c2", totalCents: 700, createdAt: "2026-01-03T10:00:00Z" },
];
