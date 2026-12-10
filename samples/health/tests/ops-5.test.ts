// OPS-5 acceptance test. FAILS until the route exists - that is the ticket.
import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "../src/app.ts";

test("GET /health returns 200 ok", () => {
  assert.deepEqual(handle({ method: "GET", path: "/health" }), { status: 200, body: { status: "ok" } });
});
