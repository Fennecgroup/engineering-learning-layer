# Sample project: payments service

A small payments service used to exercise the Engineering Learning Layer. The layer itself is
installed into this folder by `../install.sh` (see the ELL block below).

Current ticket: `TICKET-PAY-142.md`.

## Commands
- `npm test` - run all tests (Node 24, native TypeScript, no deps). `tests/payments/retry.test.ts` is the acceptance spec for PAY-142 and fails until retry is implemented
- `npm run test:baseline` - the tests that should always pass

## Engineering expectations
- Node runs TS in strip-only mode: no constructor parameter properties, enums or namespaces; use `import type` for types.
- Every change ships with tests. Do not mark work done until `npm test` passes.
- Money is integer minor units. Never use floats for amounts.
- Changes that call the payment provider need their failure modes reviewed before merge.

<!-- ELL:BEGIN -->
## Engineering Learning Layer
- Delivery speed is preserved: a checkpoint never blocks shipping. Checkpoints inform review; CI and human review approve code.
- Use `/guided-build` for feature work and `/learning-check` to challenge an existing diff.
- The `learning-mentor` subagent is read-only. The parent session relays its question; the mentor never answers for the developer.
- `/guided-build` starts with a developer **pre-mortem**: the builder asks what could go wrong and does not volunteer its own risk analysis first (except to prevent real harm, see the skill).
- At most **two** questions per checkpoint. Skip (`no_checkpoint_needed`) when the change is routine and the profile shows strong evidence.
- Record each checkpoint with `python3 -I scripts/learning/update-learning-profile.py record ...` (see the skills). Records live in `.learning/`, are gitignored, and must never be committed or pasted into PRs.
- Absence of evidence is not a knowledge gap: "not_assessed" is a valid state.
- Test command for checkpoints: see the project's commands above (the skills run it before a checkpoint).
<!-- ELL:END -->
