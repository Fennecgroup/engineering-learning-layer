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

## Development

```bash
./test.sh                    # kit tests, sample tests, and a check that sample/ matches kit/
```

After changing anything in `kit/`, run `./install.sh sample --force` to refresh the sample copy.

## Requirements
Python 3.10+, Node 24+ (sample only), bash. Learning records are personal: never commit `.learning/` or paste it into PRs.
