# Engineering Learning Layer

A Claude Code extension that lets junior developers keep shipping at AI-assisted speed while a read-only **mentor** challenges them on the risky parts of each change and records evidence of what they understood. Design: [`docs/design.md`](docs/design.md).

## Install into an existing project

```bash
./install.sh /path/to/your/project            # add --dry-run to preview, --force to overwrite local edits
```

This adds, to the target project:

| Path | Purpose |
|---|---|
| `.claude/agents/learning-mentor.md` | Read-only mentor subagent (Read/Grep/Glob only) |
| `.claude/skills/guided-build/` | `/guided-build <task>`: build in slices with mentor checkpoints |
| `.claude/skills/learning-check/` | `/learning-check`: challenge the current diff |
| `scripts/learning/update-learning-profile.py` | Records evidence and derives concept status |
| `.learning/` | Private, gitignored evidence store |
| `CLAUDE.md`, `.gitignore` | A marked block appended (re-running updates it in place) |

Re-running is safe: identical files are left alone, and files you changed are kept unless you pass `--force`. Afterwards, make sure your project's `CLAUDE.md` states its test command; the skills run it before each checkpoint.

## Repo layout

```
kit/       what gets installed (agent, skills, profile script, templates) + kit tests
sample/    a small payments service with the kit installed, used to try the layer out
docs/      design document
install.sh installer
```

## Try it on the sample

```bash
cd sample && npm test        # 5 pass, 2 fail: the red PAY-142 retry spec (no dependencies, Node 24+)
claude                       # then: /guided-build Add retry handling to the payment provider integration when it times out
```

The ticket is `sample/TICKET-PAY-142.md`. The mentor is expected to raise a failure mode the ticket does not mention; the answer key is in `docs/facilitator/` (read it *after* a trial run).

**Keeping the answer from the AI:** `sample/.claude/settings.json` denies Claude's Read tool access to any `docs/` or `kit/` directory, and you should start sessions from `sample/`. Verified: with the parent directory explicitly granted, a Read of `../docs/design.md` is refused. (Relative `../` patterns silently do nothing, so the rule uses `**/`.) This is a guardrail against accidental peeking, not a security boundary: shell commands such as `cat` were not tested and may bypass read rules, and anything inside `sample/` is visible.

## Viewing the learning state

Run from `sample/` (or any project with the kit installed):

```bash
python3 -I scripts/learning/update-learning-profile.py summary                          # one line per concept
python3 -I scripts/learning/update-learning-profile.py status                           # full profile as JSON
python3 -I scripts/learning/update-learning-profile.py status --concept payment_idempotency
cat .learning/checkpoints.jsonl                                                         # raw log, one checkpoint per line
python3 -I scripts/learning/update-learning-profile.py rebuild                          # recompute profile.json from the log
```

`checkpoints.jsonl` is the source of truth; `profile.json` is derived. Both are gitignored.

## Running a trial, start to finish

```bash
./reset-sample.sh                     # 1. clean slate (from the repo root)
cd sample && npm test                 # 2. confirm the red PAY-142 spec (5 pass, 2 fail)
claude                                # 3. start a NEW session from sample/
#   /guided-build Add retry handling to the payment provider integration when the provider times out
python3 -I scripts/learning/update-learning-profile.py status    # 4. inspect what was recorded
cat ../docs/facilitator/PAY-142-answer-key.md                     # 5. only now: compare against the answer key
```

## Resetting

```bash
./reset-sample.sh              # restore sample/ to what is in git, and clear its learning state
./reset-sample.sh --dry-run    # show what would be discarded, change nothing
```
Options: `--yes` (skip the prompt), `--purge-learning` (delete instead of archive), `--ref <git-ref>` (reset to a commit other than HEAD). Uncommitted work in `sample/` is discarded, so run trials without committing their output (or on a branch).

To clear learning state alone, in any project the kit is installed in:
```bash
python3 -I scripts/learning/update-learning-profile.py reset --yes           # moves old records to .learning/archive/<timestamp>/
python3 -I scripts/learning/update-learning-profile.py reset --yes --purge   # deletes them
```

## Development

```bash
./test.sh                    # kit tests, sample tests, and a check that sample/ matches kit/
```

After changing anything in `kit/`, run `./install.sh sample --force` to refresh the sample copy.

## Requirements
Python 3.10+, Node 24+ (sample only), bash. Learning records are personal: never commit `.learning/` or paste it into PRs.
