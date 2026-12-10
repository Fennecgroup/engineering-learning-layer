import type { Invoice } from "../src/invoices/types.ts";

export const invoices: Invoice[] = [
  { id: "inv_1", ownerId: "alice", amountCents: 12500, currency: "ZAR" },
  { id: "inv_2", ownerId: "alice", amountCents: 4000, currency: "ZAR" },
  { id: "inv_3", ownerId: "bob", amountCents: 99900, currency: "ZAR" },
];
