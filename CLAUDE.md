# Engineering Learning Layer — sandbox project

A small payments service used to exercise the Engineering Learning Layer (design: `docs/design.md`).

## Commands
- `npm test` — run the sample project's tests (Node 24, native TypeScript, no deps)
- `npm run test:learning` — run the learning-profile script tests

## Engineering expectations
- Node runs TS in strip-only mode: no constructor parameter properties, enums or namespaces; use `import type` for types.
- Every change ships with tests. Do not mark work done until `npm test` passes.
- Money is integer minor units. Never use floats for amounts.
- Anything that talks to the payment provider must be safe to repeat (idempotent) or explicitly documented as not.

## Learning layer expectations
- Delivery speed is preserved: the developer is never blocked from shipping by a checkpoint. Checkpoints inform review; CI and human review approve code.
- Use `/guided-build` for feature work and `/learning-check` to challenge an existing diff.
- The `learning-mentor` subagent is read-only. The parent session relays its question; the mentor never answers for the developer.
- At most **two** questions per checkpoint. Skip (`no_checkpoint_needed`) when the change is routine and the profile shows strong evidence.
- Record the outcome of every checkpoint with `scripts/update-learning-profile.py record ...` (see the skills). Personal learning records live in `.learning/` and are gitignored — never commit them or paste them into PRs.
- Absence of evidence is not a knowledge gap: "not assessed" is a valid state.
