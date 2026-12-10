---
name: concepts-refresh
description: Scan this project for likely-relevant engineering concepts and review pending concept proposals (from the scan or from the mentor). Use when the user types /concepts-refresh, after adding major dependencies, or when concept proposals are waiting.
---

# /concepts-refresh

Keeps the concept list accurate for this project. **Nothing is added without the developer's explicit say-so**: a wrong or overly specific concept fragments the learning profile.

**Setup check (one line, then continue):** if this project's `CLAUDE.md` has no `Engineering Learning Layer` block, say in one line that the project has not opted in (project concepts and the test command may be missing), and carry on.

## Steps

1. **Scan (dry run).** Run `python3 -I __ELL_SCRIPT__ concepts scan` and show the developer what it found: signals, relevant existing concepts, new candidates. If there are no manifests or no signals, say so and continue to step 3.
2. **Save, if they agree.** Run the same command with `--write`. This records which concepts are relevant to this project in `.claude/learning/concepts.json` and queues new candidates as proposals.
3. **Review proposals.** Run `python3 -I __ELL_SCRIPT__ concepts list --proposed`. For each pending proposal, show it and ask the developer to choose:
   - **Approve** as a project concept: `concepts approve <id>` (it also syncs into their global core list).
   - **Merge** into an existing concept if it is really the same principle: `concepts approve <id> --merge-into <existing-id>` (past evidence then counts toward the existing concept).
   - **Reject**: `concepts reject <id>`.
   Judge with them: a concept should name a transferable principle, not a specific situation. Suggest merging when a proposal is a narrower version of an existing concept.
4. **Finish.** Run `concepts sync`, then remind the developer that `.claude/learning/concepts.json` is meant to be **committed** so teammates share the project's concepts. Do not commit it for them.

## Rules
- Never approve, merge or reject without the developer choosing.
- Do not edit `concepts.json` files by hand; use the commands.
- Keep it short: this is housekeeping, not a lesson.
