import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "../src/app.ts";

test("serves the version", () => {
  assert.deepEqual(handle({ method: "GET", path: "/version" }), { status: 200, body: { version: "1.0.0" } });
});

test("unknown routes are 404", () => {
  assert.equal(handle({ method: "GET", path: "/nope" }).status, 404);
});
