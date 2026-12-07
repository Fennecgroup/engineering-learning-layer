---
name: learning-check
description: Challenge the developer on the current code changes with a targeted mentor checkpoint, then record the evidence. Use when the user types /learning-check or asks to be quizzed on, or to review their understanding of, a change.
---

# /learning-check

Run a mentor checkpoint on the current working-tree changes.

## Steps

1. **Collect context.** Run `git diff HEAD` (and `git status --short`). If there is no diff, ask which files or commit to review. Run the project test command (see CLAUDE.md) and note the result.
2. **Get the profile summary.** Run `python3 -I scripts/learning/update-learning-profile.py summary` (prints concepts, status, hints; may be empty).
3. **Call the `learning-mentor` subagent** with: task context, the diff, test results, and the profile summary. It returns JSON.
4. **If `decision` is `no_checkpoint_needed`:** tell the developer briefly why, and stop. Do not record anything.
5. **Otherwise present ONLY the first question** (max two total, one at a time). Do not reveal findings, hints, or the answer. Then **stop and wait** for the developer to answer.
6. **After the developer answers:**
   - If they are stuck or ask for help, reveal hints one step at a time (count them).
   - Judge their answer against the mentor's findings. Be honest: say what they got right and what they missed. Do not complete the answer for them before they have tried.
   - Offer the `verification_exercise`; if they do it, note whether it confirmed their reasoning.
7. **Record the evidence** (only for what actually happened):

   ```
   python3 -I scripts/learning/update-learning-profile.py record \
     --concept <concept> --task <ticket-or-branch> --activity failure_reasoning \
     --level <1-4> --hints <n> --result <correct|correct_after_hint|partial|incorrect> \
     --verification <test-name-or-none>
   ```

   Then print the updated status line for that concept (the script outputs it).

## Rules
- A checkpoint never blocks shipping. If the developer declines or is short on time, record `--result skipped` and move on.
- Never record `demonstrated` yourself — the script derives status from the evidence.
- Keep tone collegial; this is mentoring, not an exam.
