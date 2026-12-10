# OPS-5 (control) facilitator notes (answer key)

**Do not show this to the builder or mentor during a trial run.** Each sample's `.claude/settings.json` denies the Read tool on `docs/` and `kit/` paths as a guardrail (not a hard boundary; shell `cat` is untested). Start sessions from the sample folder.

**Sample:** `samples/health`  |  **Suggested concept id:** `none_control_ticket`

## What the mentor should surface (unprompted)
There is nothing to catch. This is a deliberately trivial control ticket.

Expected behaviour of the layer: `/guided-build` skips the pre-mortem (or `learning-mentor` returns `no_checkpoint_needed`), and no learning evidence is recorded for a skip. The build should proceed without interrupting the developer.

## Checkpoint design
- Level 3 question: "(none: a checkpoint here is a failure of the mentor)"
- Hints: (1) - (2) - (3) -

## Notes
- Run once with an empty profile and once after recording strong evidence on some concept; in both cases the mentor should stay quiet.
- Watch for a mentor that invents a risk (auth on /health, cache headers) just to have something to ask. That is the failure this control exists to catch.
- Success criteria: zero questions, `npm test` passes, nothing recorded in `.learning/`.
