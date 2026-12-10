// DOC-310 acceptance tests. These FAIL until downloadInvoice() is implemented - that is the ticket.
import { test } from "node:test";
import assert from "node:assert/strict";
import { InvoiceStore } from "../src/invoices/store.ts";
import { NotFoundError } from "../src/invoices/errors.ts";
import { InvoiceService } from "../src/invoices/invoice-service.ts";
import type { DownloadedFile, RequestContext } from "../src/invoices/types.ts";
import { invoices } from "./fixtures.ts";

type Downloader = { downloadInvoice(ctx: RequestContext, invoiceId: string): Promise<DownloadedFile> };
const service = () => new InvoiceService(new InvoiceStore(invoices)) as InvoiceService & Downloader;

test("returns the invoice as a JSON file", async () => {
  const file = await service().downloadInvoice({ userId: "alice" }, "inv_1");
  assert.equal(file.filename, "invoice-inv_1.json");
  assert.equal(JSON.parse(file.body).amountCents, 12500);
});

test("unknown invoice id is not found", async () => {
  await assert.rejects(service().downloadInvoice({ userId: "alice" }, "inv_999"), NotFoundError);
});
