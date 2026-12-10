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
| `.claude/skills/guided-build/` | `/guided-build <task>`: developer-first pre-mortem, then build in slices with mentor checkpoints |
| `.claude/skills/learning-check/` | `/learning-check`: challenge the current (uncommitted) diff |
| `scripts/learning/update-learning-profile.py` | Records evidence and derives concept status |
| `.learning/` | Private, gitignored evidence store |
| `CLAUDE.md`, `.gitignore` | A marked block appended (re-running updates it in place) |

Re-running is safe: identical files are left alone, and files you changed are kept unless you pass `--force`. Afterwards, make sure your project's `CLAUDE.md` states its test command; the skills run it before each checkpoint.

## Repo layout

```
kit/         what gets installed (agent, skills, profile script, templates) + kit tests
samples/     practice projects, each with the kit installed and one ticket to build
docs/        design document; docs/facilitator/ holds the answer keys
install.sh   installer
test.sh      all checks
reset-sample.sh  reset a sample and its learning state
```

## Samples

Each sample is a tiny dependency-free project (Node 24, native TypeScript) with a one-sentence ticket, a green baseline, and a **red acceptance spec** for the ticket. The naive solution turns the spec green but hides a real problem the mentor should draw out. Answer keys live in `docs/facilitator/`; read them only after a trial.

| Sample | Ticket | Concept family |
|---|---|---|
| `payments` | PAY-142 retry on provider timeout | Idempotency, ambiguous failures |
| `inventory` | INV-201 reserve stock | Race conditions (check-then-act) |
| `invoices` | DOC-310 download an invoice | Authorization (IDOR) |
| `pricing` | PRC-77 cart total with discount and VAT | Money arithmetic, rounding |
| `orders` | ORD-12 list a customer's orders | Unbounded queries, pagination |
| `health` | OPS-5 `/health` endpoint | **Control**: the mentor should stay quiet |

## Running a trial, start to finish

```bash
./reset-sample.sh inventory                         # 1. clean slate (from the repo root)
cd samples/inventory && npm test                    # 2. confirm the red spec
claude                                              # 3. start a NEW session from the sample folder
#   /guided-build Add a reserve(sku, qty) operation to InventoryService that fails if there isn't enough stock
python3 -I scripts/learning/update-learning-profile.py status    # 4. inspect what was recorded
cat ../../docs/facilitator/INV-201-answer-key.md                 # 5. only now: compare against the answer key
```

The ticket text for each sample is in its `TICKET-*.md`. `/learning-check` reviews an existing uncommitted diff (edit a tracked file first; brand-new untracked files aren't seen).

**Keeping the answer from the AI:** each sample's `.claude/settings.json` denies Claude's Read tool access to any `docs/` or `kit/` directory, and you should start sessions from the sample folder. Verified: with the parent directory explicitly granted, a Read of `docs/design.md` is refused. (Relative `../` patterns silently do nothing, so the rule uses `**/`.) This is a guardrail against accidental peeking, not a security boundary: shell commands such as `cat` were not tested and may bypass read rules, and anything inside a sample is visible.

## Viewing the learning state

Run from a sample folder (or any project with the kit installed):

```bash
python3 -I scripts/learning/update-learning-profile.py summary                          # one line per concept
python3 -I scripts/learning/update-learning-profile.py status                           # full profile as JSON
python3 -I scripts/learning/update-learning-profile.py status --concept payment_idempotency
cat .learning/checkpoints.jsonl                                                         # raw log, one checkpoint per line
python3 -I scripts/learning/update-learning-profile.py rebuild                          # recompute profile.json from the log
```

`checkpoints.jsonl` is the source of truth; `profile.json` is derived. Both are gitignored. Each sample keeps its own `.learning/`.

## Resetting

```bash
./reset-sample.sh inventory            # restore samples/inventory to what is in git and clear its learning state
./reset-sample.sh --all                # every sample
./reset-sample.sh inventory --dry-run  # show what would be discarded, change nothing
```
Options: `--yes` (skip the prompt), `--purge-learning` (delete instead of archive), `--ref <git-ref>` (reset to a commit other than HEAD). Uncommitted work in the sample is discarded, so run trials without committing their output (or on a branch).

To clear learning state alone, in any project the kit is installed in:
```bash
python3 -I scripts/learning/update-learning-profile.py reset --yes           # moves old records to .learning/archive/<timestamp>/
python3 -I scripts/learning/update-learning-profile.py reset --yes --purge   # deletes them
```

## Development

```bash
./test.sh        # kit tests; per sample: kit in sync, baseline passes, acceptance spec is red
```

After changing anything in `kit/`, refresh the samples: `for s in samples/*/; do ./install.sh $s --force; done`.

## Requirements
Python 3.10+, Node 24+ (samples only), bash. Learning records are personal: never commit `.learning/` or paste it into PRs.
