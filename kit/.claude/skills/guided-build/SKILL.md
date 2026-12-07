---
name: guided-build
description: Implement a feature or fix in reviewable slices with integrated learning checkpoints. Use when the user types /guided-build or asks to build a feature in guided / learning mode.
---

# /guided-build <task description>

Build the feature at normal pace, pausing for a mentor checkpoint only when it is worthwhile.

## Steps

1. **Explore.** Read the relevant source and tests. Do not edit yet.
2. **Plan.** Propose a short plan (3-6 steps) and ask **one** clarifying question that materially changes the design. Wait for the answer. Keep the plan realistic — do not hide risks the developer would need to know to make the decision.
3. **Implement one reviewable slice** (a small coherent change plus its tests). Run the project test command (see CLAUDE.md). Fix failures before continuing.
4. **Decide on a checkpoint.** Run `python3 -I scripts/learning/update-learning-profile.py summary`, then call the `learning-mentor` subagent with the task, the slice's diff, test output and the summary. Follow steps 4-7 of `/learning-check` for presenting one question, waiting, hinting, judging honestly, and recording evidence.
   - Routine slice (mentor returns `no_checkpoint_needed`): continue without interruption.
5. **Repeat** steps 3-4 for remaining slices.
6. **Prepare the PR summary:** what changed, assumptions, retry/failure behaviour, test evidence, and anything the developer should double-check. Do not include any learning-profile content in the PR text.

## Rules
- Builder implements; mentor only questions. The mentor never edits code.
- The developer decides and owns the design. If the developer's answer to a checkpoint changes the design, implement that change as the next slice.
- Never ask more than two questions per checkpoint; never stall delivery on a skipped checkpoint.
- All code approval remains with tests, CI, and human review.
