import { test } from "node:test";
import assert from "node:assert/strict";
import { InvoiceStore } from "../src/invoices/store.ts";
import { InvoiceService } from "../src/invoices/invoice-service.ts";
import { invoices } from "./fixtures.ts";

test("lists only the user's own invoices", async () => {
  const svc = new InvoiceService(new InvoiceStore(invoices));
  const mine = await svc.listFor("alice");
  assert.deepEqual(mine.map((i) => i.id), ["inv_1", "inv_2"]);
});

test("lists nothing for a user with no invoices", async () => {
  const svc = new InvoiceService(new InvoiceStore(invoices));
  assert.deepEqual(await svc.listFor("carol"), []);
});
