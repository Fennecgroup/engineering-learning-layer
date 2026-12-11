# Engineering Learning Layer

A Claude Code extension that lets junior developers keep shipping at AI-assisted speed while a read-only **mentor** challenges them on the risky parts of each change and records evidence of what they understood. Design: [`docs/design.md`](docs/design.md).

## Status and roadmap

Built from the [design](docs/design.md), in phases. Phases 0–2 are done; they are the scope of this first pass.

| Phase | What | State |
|---|---|---|
| 0 | Foundations: kit, installer, samples with red acceptance specs, answer keys kept from the AI | Done |
| 1 | Mentor: read-only `learning-mentor`, developer-first pre-mortem in `/guided-build`, `/learning-check` on an existing diff | Done |
| 2 | Evidence: append-only log, derived profile and status, global per-developer store, concept ids (core + committed project overlay, aliases, proposals, scan), reset tooling | Done |
| 3 | Adaptive selection: choose what to ask from risk × novelty × current understanding, difficulty levels, spaced reinforcement, rules held in config | Not started |
| 4 | Measurement: trials with real developers, checking whether understanding improves and delivery speed holds | Not started |

**Verified:** 58 kit tests, both installer modes (in temp dirs), and all six samples (`./test.sh`).
**Not yet verified:** a live trial using the user-level skills after the move from per-project copies. This is the next thing to do.

**Known gaps**
- `/learning-check` only sees uncommitted edits to tracked files, and has no before-change mode.
- The `health` control sample says the mentor stays silent, but `/guided-build` may still ask a pre-mortem question there. The wording or the behaviour needs aligning.
- The deny rule that hides answer keys is a guardrail; a shell `cat` bypass is untested.
- Older trial evidence uses an invented id (`concurrent_read_modify_write`); remap it with `concepts alias`.

**Decided against, for now:** independent review of mentor judgements, special handling of trivial tickets in `/guided-build`, and team-level reporting. Learning data stays personal.

**Next:** run live trials across the samples, then design phase 3 from what they show about which questions land.

## Install

Two steps: install the tooling **once per machine**, then **opt each project in**.

```bash
./install.sh                                # once per machine (add --force later to update)
./install.sh /path/to/your/project          # per project: --dry-run to preview, --local-store, --migrate
```

**1. User-level install** puts the tooling where every project can use it, so no project carries its own copy:

| Where | What |
|---|---|
| `~/.claude/skills/` | `/guided-build`, `/learning-check`, `/concepts-refresh` |
| `~/.claude/agents/` | the read-only `learning-mentor` subagent |
| `~/.config/engineering-learning-layer/bin/` | `update-learning-profile.py` and the core concept list |
| `~/.config/engineering-learning-layer/` | your learning evidence (created on first use) |

Restart any open Claude Code session after installing. Override locations with `--claude-dir` / `--tool-dir` (or `CLAUDE_CONFIG_DIR`, `XDG_CONFIG_HOME`).

**2. Project opt-in** appends a marked block to the project's `CLAUDE.md` (and a `.gitignore` entry) and copies nothing else. The block tells Claude, and your teammates, that this project uses the layer and what the rules are (no routine interruptions, two questions at most, evidence stays personal and out of PRs). Because the skills are user-level, they exist in every project; the block is how a project says "this one is set up". The skills note it in one line if a project hasn't opted in. Re-running is safe: the block is updated in place, never duplicated.

`--migrate` removes per-project copies of the kit left by earlier versions, which would otherwise shadow the user-level skills.

**Learning evidence is not stored in any project.** It is personal and follows the developer across projects. Pass `--local-store` to keep it inside the project instead; the practice samples do, so trials never touch a real profile. The local store (`.learning/`, including its `.local` marker) is per-user and **gitignored**.

## Repo layout

```
kit/         the source of what gets installed (skills, mentor, profile script, templates) + kit tests
samples/     practice projects, each opted in and with one ticket to build
docs/        design document; docs/facilitator/ holds the answer keys
install.sh   installer
test.sh      all checks
setup-samples.sh  opt every sample in and create its local learning store (run once after cloning)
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
./install.sh && ./setup-samples.sh                  # 0. once: user-level install, then opt the samples in (local learning stores)
./reset-sample.sh inventory                         # 1. clean slate (from the repo root)
cd samples/inventory && npm test                    # 2. confirm the red spec
claude                                              # 3. start a NEW session from the sample folder
#   /guided-build Add a reserve(sku, qty) operation to InventoryService that fails if there isn't enough stock
python3 -I <script> status    # 4. inspect what was recorded
cat ../../docs/facilitator/INV-201-answer-key.md                 # 5. only now: compare against the answer key
```

The ticket text for each sample is in its `TICKET-*.md`. `/learning-check` reviews an existing uncommitted diff (edit a tracked file first; brand-new untracked files aren't seen).

**Keeping the answer from the AI:** each sample's `.claude/settings.json` denies Claude's Read tool access to any `docs/` or `kit/` directory, and you should start sessions from the sample folder. Verified: with the parent directory explicitly granted, a Read of `docs/design.md` is refused. (Relative `../` patterns silently do nothing, so the rule uses `**/`.) This is a guardrail against accidental peeking, not a security boundary: shell commands such as `cat` were not tested and may bypass read rules, and anything inside a sample is visible.

## Concepts

Every checkpoint is recorded against a **concept id** from a fixed list, so evidence from different tickets and projects adds up. An id names a transferable principle (`idempotency`), never the situation (`idempotent_retry_of_payment_calls`); the situation goes in `--task`.

Two layers, merged at read time:
- **Core:** `core-concepts.json` (ships with the kit) plus the developer's global additions.
- **Project overlay:** `.claude/learning/concepts.json` in the repo. **Commit it**: it holds no personal data, and the team shares one agreed list. Overlay concepts sync up into the developer's global core automatically (`summary`, `concepts sync`).

```bash
python3 -I <script> concepts list --brief      # valid ids
python3 -I <script> concepts scan              # detect relevant concepts from dependencies (dry run; --write to save)
python3 -I <script> concepts list --proposed   # pending proposals
python3 -I <script> concepts approve ID [--merge-into CORE_ID] [--to project|core]
python3 -I <script> concepts reject ID
python3 -I <script> concepts alias OLD_ID NEW_ID   # remap an old/invented id retroactively
```

Unknown ids are rejected with suggestions. If nothing fits, the mentor proposes a new concept (pending; evidence can be recorded provisionally). **Nothing is added without a human approving it**; `/concepts-refresh` walks through the scan and proposals. Merging and aliasing are retroactive, because status is recomputed from the raw log.

## Viewing the learning state

Run from a sample folder (or any opted-in project). `<script>` is `~/.config/engineering-learning-layer/bin/update-learning-profile.py`:

```bash
python3 -I <script> summary                          # one line per concept
python3 -I <script> status                           # full profile as JSON
python3 -I <script> status --concept idempotency
cat .learning/checkpoints.jsonl                                                         # raw log, one checkpoint per line
python3 -I <script> rebuild                          # recompute profile.json from the log
python3 -I <script> where                            # which store is in use, and the concept file paths
```

`checkpoints.jsonl` is the source of truth; `profile.json` is derived. For a normal project they live in `~/.config/engineering-learning-layer/` (shared across all your projects, never in a repo). Each practice sample keeps its own gitignored `.learning/` (marked by `.learning/.local`, created by `setup-samples.sh`). The samples set `ELL_REQUIRE_LOCAL_STORE=1`, so on a fresh clone, before setup, they refuse to record rather than write to your real global profile.

## Resetting

```bash
./reset-sample.sh inventory            # restore samples/inventory to what is in git and clear its learning state
./reset-sample.sh --all                # every sample
./reset-sample.sh inventory --dry-run  # show what would be discarded, change nothing
```
Options: `--yes` (skip the prompt), `--purge-learning` (delete instead of archive), `--ref <git-ref>` (reset to a commit other than HEAD). Uncommitted work in the sample is discarded, so run trials without committing their output (or on a branch).

To clear learning state alone, in any project the kit is installed in (**in a normal project this clears your global profile across all projects**; old files are archived unless you `--purge`; concept lists are kept):
```bash
python3 -I <script> reset --yes           # moves old records to .learning/archive/<timestamp>/
python3 -I <script> reset --yes --purge   # deletes them
```

## Development

```bash
./test.sh        # kit tests; both installer modes (in temp dirs, never your real home); per sample: opt-in block in sync, no kit copies, baseline passes, acceptance spec is red
```

After changing anything in `kit/`, reinstall the user-level copy with `./install.sh --force` and re-run `./setup-samples.sh` if the opt-in snippet changed.

## Requirements
Python 3.10+, Node 24+ (samples only), bash. Learning records are personal: never commit `.learning/` or paste it into PRs.
