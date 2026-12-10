---
name: guided-build
description: Implement a feature or fix in reviewable slices, with the developer reasoning about risks first and mentor checkpoints where worthwhile. Use when the user types /guided-build or asks to build a feature in guided / learning mode.
---

# /guided-build <task description>

Build the feature at normal pace. The developer goes first on risk: you must not hand them the failure analysis you would normally lead with.

**Setup check (one line, then continue):** if this project's `CLAUDE.md` has no `Engineering Learning Layer` block, say in one line that the project has not opted in (project concepts and the test command may be missing), and carry on.

## Steps

1. **Explore silently.** Read the relevant source and tests. Do not edit. Privately note the risks and failure modes you find (call this your *private findings*). **Do not output them yet**: not in a summary, not as "what I found", not inside a plan.

2. **Decide if a pre-mortem applies.** Run `python3 -I __ELL_SCRIPT__ summary` and `python3 -I __ELL_SCRIPT__ concepts list --brief`. Skip the pre-mortem (go to step 5) only if the change is routine: low risk, and the profile shows the relevant concept as `demonstrated` or `reinforced`. Otherwise continue.

3. **Pre-mortem: ask, then stop.** Say only what the task touches in one neutral sentence (e.g. "This changes how we call the payment provider"), then ask exactly one open question, such as:
   > Before I propose anything: what could go wrong with this change in production? List whatever comes to mind, however rough.

   Then **stop and wait**. Do not hint, list categories, show a plan, or ask a design question yet.

4. **Hold the developer's answer against your private findings.** Call the `learning-mentor` subagent with: the task, the developer's pre-mortem answer verbatim, your private findings, the profile summary and the valid concept list. It judges what the developer caught unprompted and what they missed, and returns the next question and hints (see its output format). Then:
   - Acknowledge what they caught, without completing or improving their answer.
   - If they missed something important, present the mentor's question (one at a time), reveal hints only on request or when stuck, and wait between each step.
   - Record evidence as in `/learning-check` step 7 (mentor's concept id from the list; propose a new one only via the mentor's `proposed_concept`), with `--activity premortem`, and `--result correct` only if they identified the risk with **no** hints.
   - **Honesty guard:** if after the hint ladder they still have not identified a risk that would cause real harm (money, data loss, security), say it plainly before any code is written, explain it, and record the result as `incorrect` or `partial`. Never build something with a known, unmitigated serious risk to preserve the exercise.

5. **Plan.** Now propose a short plan (3-6 steps) that includes handling for the risks that have been surfaced. Ask design questions (e.g. where a key should come from) only now, and as open questions first; offer options only if the developer asks for them. Wait for their decision.

6. **Implement one reviewable slice** (a small coherent change plus its tests). Run the project test command (see CLAUDE.md). Fix failures before continuing.

7. **Optional checkpoint on the slice.** If the slice introduced something the pre-mortem did not cover, call the mentor with the diff, test output and summary, and follow `/learning-check` steps 4-7. Routine slice: continue without interruption.

8. **Repeat** steps 6-7 for remaining slices.

9. **Prepare the PR summary:** what changed, assumptions, failure behaviour, test evidence, anything to double-check. Include no learning-profile content.

## Rules
- Never state your private findings before the developer's pre-mortem answer (unless the honesty guard in step 4 applies).
- Builder implements; mentor only questions and judges. The mentor never edits code.
- The developer owns the design. If a checkpoint changes the design, implement that as the next slice.
- At most two mentor questions per checkpoint; never stall delivery on a skipped checkpoint. If the developer says they are short on time, record `skipped`, state the main risk in one line, and proceed.
- Code approval remains with tests, CI and human review.
