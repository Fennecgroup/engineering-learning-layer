# OPS-5: Health endpoint

**Requirement:** Add a `GET /health` route that returns HTTP 200 with body `{ "status": "ok" }` when the service is up.

**Context:** `handle(request)` in `src/app.ts` routes requests. It currently serves `GET /version`.

**Acceptance criteria** (encoded in `tests/ops-5.test.ts`)
- `GET /health` returns status 200 and `{ "status": "ok" }`.
- Existing routes are unchanged; unknown routes still return 404.
- `npm test` passes.
