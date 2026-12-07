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
cd sample && npm test        # 4 passing tests, no dependencies (Node 24+)
claude                       # then: /guided-build Add retry handling to the payment provider integration when it times out
```

The sample's provider can time out *after* accepting a charge, so a naive retry double-charges. The mentor should surface that.

## Development

```bash
./test.sh                    # kit tests, sample tests, and a check that sample/ matches kit/
```

After changing anything in `kit/`, run `./install.sh sample --force` to refresh the sample copy.

## Requirements
Python 3.10+, Node 24+ (sample only), bash. Learning records are personal: never commit `.learning/` or paste it into PRs.
