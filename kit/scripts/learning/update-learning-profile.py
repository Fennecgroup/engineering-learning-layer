#!/usr/bin/env python3
"""Learning profile and concept store for the Engineering Learning Layer.

Evidence is appended to checkpoints.jsonl (append-only source of truth); profile.json is derived.
Status is computed here from the evidence, never asserted by the model.

WHERE DATA LIVES (see `where`), first match wins:
  1. $ELL_LEARNING_DIR                      (explicit override; used by tests)
  2. <project>/.learning/ if it has a `.local` marker file   (practice samples)
     <project> = nearest ancestor of the current directory with .learning/.local, .claude/, CLAUDE.md or .git
  3. ~/.config/engineering-learning-layer/  (default: global, per developer, across projects)
Set ELL_REQUIRE_LOCAL_STORE=1 to refuse step 3 (practice samples do, so trials cannot touch a real profile).

CONCEPTS are two layers, merged at read time:
  core     = core-concepts.json (ships with the kit) + <store>/concepts.json (global additions)
  project  = <project>/.claude/learning/concepts.json (committed, shared with the team)
Project concepts sync up into the global core (`concepts sync`, also run by `summary`).
A concept id names a transferable principle, not a situation: put situation detail in --task.

Usage:
  record --concept ID --task T --activity A --level 1-4 --hints N --result R [--verification V]
  summary | status [--concept ID] | rebuild | where
  reset --yes [--purge]                    # clears the whole store (global by default!)
  concepts list [--brief] [--proposed]
  concepts propose --id ID --name N --family F --description D [--source mentor|scan|manual]
  concepts approve ID [--merge-into CORE_ID] [--to project|core]
  concepts reject ID
  concepts alias OLD_ID NEW_ID             # remap an old/invented id onto a real concept (retroactive)
  concepts sync
  concepts scan [--write]                  # detect likely-relevant concepts from the project
"""
import argparse
import difflib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

RESULTS = ("correct", "correct_after_hint", "partial", "incorrect", "skipped")
ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")


# ----------------------------------------------------------------------------- locations

def script_dir() -> Path:
    return Path(__file__).resolve().parent


def project_root() -> Path:
    """The project being worked on, found from the current directory (the script is installed once per
    user, not per project). Nearest ancestor holding .learning/.local, .claude/, CLAUDE.md or .git."""
    env = os.environ.get("ELL_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    cwd = Path.cwd().resolve()
    home = Path.home().resolve()
    for p in [cwd, *cwd.parents]:
        if p == home or p == Path(p.anchor):
            break  # ~/.claude must not make the home directory look like a project
        if (p / ".learning" / ".local").exists() or (p / ".claude").is_dir() \
                or (p / "CLAUDE.md").is_file() or (p / ".git").exists():
            return p
    return cwd


def project_name() -> str:
    return os.environ.get("ELL_PROJECT") or project_root().name


def global_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "engineering-learning-layer"


def resolve_store() -> tuple[Path, str]:
    env = os.environ.get("ELL_LEARNING_DIR")
    if env:
        return Path(env), "env override"
    local = project_root() / ".learning"
    if (local / ".local").exists():
        return local, "project-local"
    return global_dir(), "global"


def data_dir() -> Path:
    d, _ = resolve_store()
    d.mkdir(parents=True, exist_ok=True)
    return d


def overlay_path() -> Path:
    return project_root() / ".claude" / "learning" / "concepts.json"


# ----------------------------------------------------------------------------- io helpers

def warn(msg: str) -> None:
    print(f"warning: {msg}", file=sys.stderr)


def read_json(p: Path, default):
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text())
    except (json.JSONDecodeError, OSError) as e:
        warn(f"cannot read {p}: {e}")
        return default


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            warn(f"skipping corrupt line {i} in {p.name}")
    return out


def append_jsonl(p: Path, obj: dict) -> None:
    with open(p, "a") as f:
        f.write(json.dumps(obj) + "\n")


# ----------------------------------------------------------------------------- concepts

def valid_entry(c) -> bool:
    return isinstance(c, dict) and isinstance(c.get("id"), str) and ID_RE.match(c["id"]) \
        and isinstance(c.get("name"), str) and isinstance(c.get("description"), str)


def load_concept_file(p: Path) -> tuple[list[dict], dict]:
    data = read_json(p, {})
    concepts = []
    for c in data.get("concepts", []):
        if valid_entry(c):
            concepts.append(c)
        else:
            warn(f"ignoring malformed concept entry in {p}: {str(c)[:60]}")
    aliases = data.get("aliases", {}) if isinstance(data.get("aliases", {}), dict) else {}
    return concepts, aliases


def load_overlay_extras() -> dict:
    return read_json(overlay_path(), {})


def effective_concepts(d: Path) -> tuple[dict, dict]:
    """Merge core defaults, global additions and the project overlay.
    Returns (concepts: id -> entry incl. 'layer', aliases: alias -> id)."""
    concepts: dict[str, dict] = {}
    aliases: dict[str, str] = {}
    layers = [("core", script_dir() / "core-concepts.json"),
              ("core", d / "concepts.json"),
              ("project", overlay_path())]
    for layer, p in layers:
        cs, al = load_concept_file(p)
        for c in cs:
            if c["id"] in concepts:
                prev = concepts[c["id"]]
                if prev["name"] != c["name"] or prev["description"] != c["description"]:
                    warn(f"{p.name}: '{c['id']}' already exists in the {prev['layer']} layer; "
                         "a layer cannot redefine it (ignored)")
                continue
            concepts[c["id"]] = {**c, "layer": layer}
        for a, target in al.items():
            if isinstance(target, str):
                aliases.setdefault(a, target)
    for cid, c in concepts.items():
        for a in c.get("aliases", []):
            if a not in concepts:
                aliases.setdefault(a, cid)
    return concepts, aliases


def canonical(cid: str, concepts: dict, aliases: dict) -> str:
    seen = set()
    while cid not in concepts and cid in aliases and cid not in seen:
        seen.add(cid)
        cid = aliases[cid]
    return cid


def proposals(d: Path) -> dict[str, dict]:
    """Current state of each proposal id (last event wins). Returns only pending ones."""
    state: dict[str, dict] = {}
    for e in read_jsonl(d / "proposed.jsonl"):
        if e.get("status") == "pending":
            state[e["id"]] = e
        elif e.get("id") in state:
            state[e["id"]] = {**state[e["id"]], "status": e["status"]}
    return {k: v for k, v in state.items() if v.get("status") == "pending"}


def sync_overlay_into_core(d: Path) -> list[str]:
    """Copy project-overlay concepts and aliases that the core lacks into the global core file."""
    core_defaults, _ = load_concept_file(script_dir() / "core-concepts.json")
    glob_path = d / "concepts.json"
    gcs, gal = load_concept_file(glob_path)
    known = {c["id"] for c in core_defaults} | {c["id"] for c in gcs}
    ocs, oal = load_concept_file(overlay_path())
    added = []
    for c in ocs:
        if c["id"] not in known:
            gcs.append({k: v for k, v in c.items() if k != "layer"})
            known.add(c["id"])
            added.append(c["id"])
    new_aliases = {a: t for a, t in oal.items() if a not in gal and a not in known}
    if added or new_aliases:
        gal.update(new_aliases)
        atomic_write(glob_path, json.dumps({"version": 1, "concepts": gcs, "aliases": gal}, indent=2) + "\n")
    return added


# ----------------------------------------------------------------------------- status derivation

def derive_status(events: list[dict]) -> tuple[str, str]:
    """Return (status, confidence) from one concept's chronological events."""
    if not events:
        return "not_assessed", "none"
    scored = [e for e in events if e["result"] != "skipped"]  # skipped = no evidence
    if not scored:
        return "not_assessed", "none"

    def independent(e):  # solved without help, at application level or above
        return e["result"] == "correct" and e["hints"] == 0 and e["level"] >= 2

    independent_tasks = {(e.get("project", ""), e["task"]) for e in scored if independent(e)}
    last = scored[-1]
    had_progress = any(e["result"] in ("correct", "correct_after_hint", "partial") for e in scored)

    if last["result"] == "incorrect" and had_progress:
        return "needs_reinforcement", "limited"
    if len(independent_tasks) >= 2:
        return "reinforced", "moderate"
    if independent_tasks:
        return "demonstrated", "limited"
    if had_progress:
        return "developing", "limited"
    return "introduced", "limited"


def load_events(d: Path) -> list[dict]:
    return read_jsonl(d / "checkpoints.jsonl")


def build_profile(events: list[dict], concepts: dict | None = None, aliases: dict | None = None,
                  pending: dict | None = None) -> dict:
    concepts = concepts or {}
    aliases = aliases or {}
    pending = pending or {}
    by_concept: dict[str, list[dict]] = {}
    for e in events:
        cid = canonical(e["concept"], concepts, aliases) if concepts else e["concept"]
        by_concept.setdefault(cid, []).append(e)
    out = {}
    for c, evs in sorted(by_concept.items()):
        status, confidence = derive_status(evs)
        if status == "not_assessed":  # only skipped checkpoints: no evidence either way
            continue
        entry = {
            "status": status,
            "confidence": confidence,
            "attempts": len(evs),
            "hints_total": sum(e["hints"] for e in evs),
            "last_seen": evs[-1]["ts"],
            "projects": sorted({e.get("project", "") for e in evs if e.get("project")}),
            "reinforcement_due": status in ("introduced", "developing", "needs_reinforcement"),
            "evidence": [
                {k: e.get(k) for k in ("project", "task", "activity", "level", "hints", "result", "verification")}
                for e in evs
            ],
        }
        if concepts:
            if c in concepts:
                pass
            elif c in pending:
                entry["provisional"] = True
            else:
                entry["unrecognised"] = True
        out[c] = entry
    return {"version": 2, "concepts": out}


def write_profile(d: Path) -> dict:
    concepts, aliases = effective_concepts(d)
    profile = build_profile(load_events(d), concepts, aliases, proposals(d))
    atomic_write(d / "profile.json", json.dumps(profile, indent=2) + "\n")
    return profile


def status_line(concept: str, entry: dict | None) -> str:
    if entry is None:
        return f"{concept}: not_assessed"
    tag = " [provisional concept]" if entry.get("provisional") else " [unrecognised concept id]" if entry.get("unrecognised") else ""
    return (f"{concept}: {entry['status']} (confidence {entry['confidence']}, "
            f"{entry['attempts']} attempt(s), {entry['hints_total']} hint(s)){tag}")


# ----------------------------------------------------------------------------- commands: evidence

def suggest(cid: str, concepts: dict, aliases: dict) -> list[str]:
    return difflib.get_close_matches(cid, list(concepts) + list(aliases), n=3, cutoff=0.5)


def cmd_record(a, d: Path) -> int:
    if not ID_RE.match(a.concept):
        print("error: --concept must be snake_case (a-z, 0-9, _)", file=sys.stderr)
        return 2
    if a.hints < 0:
        print("error: --hints must be >= 0", file=sys.stderr)
        return 2
    if a.result == "correct" and a.hints > 0:
        print("error: result 'correct' means no hints were used; use correct_after_hint", file=sys.stderr)
        return 2
    concepts, aliases = effective_concepts(d)
    pending = proposals(d)
    cid = canonical(a.concept, concepts, aliases)
    provisional = False
    if cid not in concepts:
        if cid in pending:
            provisional = True
        else:
            near = suggest(a.concept, concepts, aliases)
            hint = f" Did you mean: {', '.join(near)}?" if near else ""
            print(f"error: unknown concept '{a.concept}'.{hint}\n"
                  "  List valid ids:  concepts list --brief\n"
                  "  Nothing fits?    concepts propose --id ... --name ... --family ... --description ...",
                  file=sys.stderr)
            return 2
    event = {"ts": now(), "project": project_name(), "concept": cid, "task": a.task,
             "activity": a.activity, "level": a.level, "hints": a.hints, "result": a.result,
             "verification": a.verification}
    if cid != a.concept:
        event["recorded_as"] = a.concept
    if provisional:
        event["provisional"] = True
    append_jsonl(d / "checkpoints.jsonl", event)  # append-only log
    profile = write_profile(d)
    print(status_line(cid, profile["concepts"].get(cid)))
    return 0


def cmd_summary(_a, d: Path) -> int:
    sync_overlay_into_core(d)
    concepts, aliases = effective_concepts(d)
    profile = build_profile(load_events(d), concepts, aliases, proposals(d))
    relevant = load_overlay_extras().get("relevant", [])
    if relevant:
        print("Relevant to this project: " + ", ".join(relevant))
    if not profile["concepts"]:
        print("No learning evidence yet (all concepts: not_assessed).")
        return 0
    for c, e in profile["concepts"].items():
        due = " [reinforce when relevant]" if e["reinforcement_due"] else ""
        tag = " [provisional]" if e.get("provisional") else " [unrecognised id]" if e.get("unrecognised") else ""
        proj = f", projects {len(e['projects'])}" if e["projects"] else ""
        print(f"- {c}: {e['status']}, confidence {e['confidence']}, hints {e['hints_total']}{proj}{due}{tag}")
    print("Concepts not listed are not_assessed (no evidence, not a gap).")
    return 0


def cmd_status(a, d: Path) -> int:
    profile = write_profile(d) if (d / "checkpoints.jsonl").exists() else {"version": 2, "concepts": {}}
    if a.concept:
        concepts, aliases = effective_concepts(d)
        cid = canonical(a.concept, concepts, aliases)
        print(status_line(cid, profile["concepts"].get(cid)))
    else:
        print(json.dumps(profile, indent=2))
    return 0


def cmd_rebuild(_a, d: Path) -> int:
    profile = write_profile(d)
    print(f"rebuilt profile.json: {len(profile['concepts'])} concept(s)")
    return 0


def cmd_where(_a, d: Path) -> int:
    store, mode = resolve_store()
    print(f"store:    {store}  ({mode})")
    print(f"project:  {project_root()}  (recorded as '{project_name()}')")
    print(f"core:     {script_dir() / 'core-concepts.json'} + {store / 'concepts.json'}")
    print(f"overlay:  {overlay_path()}{'' if overlay_path().exists() else '  (none yet)'}")
    return 0


def cmd_reset(a, d: Path) -> int:
    store, mode = resolve_store()
    if not a.yes:
        print(f"error: reset clears ALL learning evidence in the {mode} store ({store}); re-run with --yes to confirm",
              file=sys.stderr)
        return 2
    targets = [p for p in (d / "checkpoints.jsonl", d / "profile.json") if p.exists()]
    if not targets:
        print("nothing to reset (no learning evidence found)")
        return 0
    if a.purge:
        for p in targets:
            p.unlink()
        print(f"deleted {len(targets)} file(s) from {d} ({mode} store)")
        return 0
    dest = d / "archive" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest.mkdir(parents=True)
    for p in targets:
        shutil.move(str(p), str(dest / p.name))
    print(f"archived {len(targets)} file(s) to {dest} and cleared the profile ({mode} store). "
          "Concept lists were kept.")
    return 0


# ----------------------------------------------------------------------------- commands: concepts

def cmd_concepts_list(a, d: Path) -> int:
    sync_overlay_into_core(d)
    concepts, aliases = effective_concepts(d)
    pend = proposals(d)
    if a.proposed:
        if not pend:
            print("no pending proposals")
        for p in pend.values():
            print(f"{p['id']}  [{p.get('source', '?')}] {p['name']} ({p['family']}): {p['description']}")
        return 0
    by_family: dict[str, list[dict]] = {}
    for c in concepts.values():
        by_family.setdefault(c.get("family", "other"), []).append(c)
    for fam in sorted(by_family):
        print(f"[{fam}]")
        for c in sorted(by_family[fam], key=lambda x: x["id"]):
            if a.brief:
                print(f"  {c['id']}: {c['description']}")
            else:
                al = ", ".join(c.get("aliases", []))
                print(f"  {c['id']} ({c['layer']}) - {c['name']}: {c['description']}" + (f"  aliases: {al}" if al else ""))
    if pend:
        print("[pending proposals (usable provisionally)]")
        for p in pend.values():
            print(f"  {p['id']}: {p['description']}")
    return 0


def cmd_concepts_propose(a, d: Path) -> int:
    if not ID_RE.match(a.id) or not ID_RE.match(a.family):
        print("error: --id and --family must be snake_case (a-z, 0-9, _)", file=sys.stderr)
        return 2
    concepts, aliases = effective_concepts(d)
    if canonical(a.id, concepts, aliases) in concepts:
        print(f"error: '{a.id}' already exists (as '{canonical(a.id, concepts, aliases)}'); use that id", file=sys.stderr)
        return 2
    if a.id in proposals(d):
        print(f"'{a.id}' is already proposed (pending); nothing to do")
        return 0
    append_jsonl(d / "proposed.jsonl", {"ts": now(), "id": a.id, "name": a.name, "family": a.family,
                                        "description": a.description, "source": a.source,
                                        "project": project_name(), "status": "pending"})
    print(f"proposed '{a.id}' (pending human review). Evidence can be recorded against it provisionally.")
    return 0


def add_to_file(p: Path, concept: dict | None, alias: tuple[str, str] | None) -> None:
    data = read_json(p, {"version": 1, "concepts": [], "aliases": {}})
    data.setdefault("concepts", [])
    data.setdefault("aliases", {})
    if concept:
        data["concepts"].append(concept)
    if alias:
        data["aliases"][alias[0]] = alias[1]
    atomic_write(p, json.dumps(data, indent=2) + "\n")


def cmd_concepts_approve(a, d: Path) -> int:
    pend = proposals(d)
    if a.id not in pend:
        print(f"error: no pending proposal '{a.id}' (see: concepts list --proposed)", file=sys.stderr)
        return 2
    prop = pend[a.id]
    target = overlay_path() if a.to == "project" else d / "concepts.json"
    if a.merge_into:
        concepts, aliases = effective_concepts(d)
        into = canonical(a.merge_into, concepts, aliases)
        if into not in concepts:
            print(f"error: --merge-into '{a.merge_into}' is not an existing concept", file=sys.stderr)
            return 2
        add_to_file(target, None, (a.id, into))
        append_jsonl(d / "proposed.jsonl", {"ts": now(), "id": a.id, "status": "merged", "into": into})
        write_profile(d)
        print(f"merged '{a.id}' into '{into}' (alias saved in {target}); past evidence now counts toward '{into}'")
    else:
        add_to_file(target, {"id": a.id, "name": prop["name"], "family": prop["family"],
                             "description": prop["description"], "aliases": []}, None)
        append_jsonl(d / "proposed.jsonl", {"ts": now(), "id": a.id, "status": "approved"})
        added = sync_overlay_into_core(d)
        write_profile(d)
        print(f"approved '{a.id}' into the {a.to} layer ({target})"
              + (f"; synced into the global core" if added else ""))
    return 0


def cmd_concepts_reject(a, d: Path) -> int:
    if a.id not in proposals(d):
        print(f"error: no pending proposal '{a.id}'", file=sys.stderr)
        return 2
    append_jsonl(d / "proposed.jsonl", {"ts": now(), "id": a.id, "status": "rejected"})
    write_profile(d)
    print(f"rejected '{a.id}'. Evidence already recorded under it is kept but flagged as an unrecognised id.")
    return 0


def cmd_concepts_alias(a, d: Path) -> int:
    concepts, aliases = effective_concepts(d)
    target = canonical(a.new_id, concepts, aliases)
    if target not in concepts:
        print(f"error: '{a.new_id}' is not an existing concept (see: concepts list --brief)", file=sys.stderr)
        return 2
    if not ID_RE.match(a.old_id):
        print("error: OLD_ID must be snake_case", file=sys.stderr)
        return 2
    if a.old_id in concepts:
        print(f"error: '{a.old_id}' is a real concept; it cannot be an alias", file=sys.stderr)
        return 2
    add_to_file(d / "concepts.json", None, (a.old_id, target))
    write_profile(d)
    print(f"'{a.old_id}' now counts as '{target}' (retroactive; saved in {d / 'concepts.json'})")
    return 0


def cmd_concepts_sync(_a, d: Path) -> int:
    added = sync_overlay_into_core(d)
    write_profile(d)
    print(f"synced {len(added)} project concept(s) into the global core: {', '.join(added) or 'nothing new'}")
    return 0


# Project scan: deterministic signals -> relevant core concepts and optional domain candidates.
SIGNALS = [
    (r"\b(stripe|paystack|adyen|braintree|paypal|payfast|square|checkout)\b", "payments library",
     ["idempotency", "partial_failure", "numeric_precision_money", "secrets_and_sensitive_data"],
     [{"id": "webhook_handling", "name": "Webhook handling", "family": "reliability",
       "description": "Verify webhook signatures, tolerate duplicate and out-of-order deliveries, respond fast."}]),
    (r"\b(pg|psycopg2?|mysql2?|sqlalchemy|prisma|typeorm|sequelize|knex|mongoose|django|activerecord|gorm|hibernate|drizzle)\b",
     "database / ORM", ["transactions_atomicity", "race_conditions", "unbounded_resource_use", "pagination_and_limits"],
     [{"id": "n_plus_one_queries", "name": "N+1 queries", "family": "scale",
       "description": "A query per row of a result set; load related data in bulk."}]),
    (r"\b(bullmq|bull|kafkajs|amqplib|rabbitmq|celery|sidekiq|nats|sqs|pubsub|kafka)\b", "queue / messaging",
     ["idempotency", "retries_and_backoff", "partial_failure", "data_consistency"],
     [{"id": "at_least_once_delivery", "name": "At-least-once delivery", "family": "reliability",
       "description": "Messages can arrive more than once and out of order; consumers must cope."}]),
    (r"\b(passport|jsonwebtoken|jose|next-auth|authlib|devise|oauth|bcrypt|argon2)\b", "authentication / tokens",
     ["object_level_authorization", "secrets_and_sensitive_data", "input_validation"],
     [{"id": "session_and_token_handling", "name": "Session and token handling", "family": "security",
       "description": "Lifetime, storage, rotation and revocation of sessions and tokens."}]),
    (r"\b(express|fastify|koa|hapi|flask|fastapi|rails|gin|spring|nestjs|nest)\b", "web framework",
     ["input_validation", "error_handling", "object_level_authorization", "pagination_and_limits"], []),
    (r"\b(multer|busboy|formidable|boto3|aws-sdk|s3)\b", "file / object uploads",
     ["input_validation", "unbounded_resource_use", "secrets_and_sensitive_data"],
     [{"id": "file_upload_safety", "name": "File upload safety", "family": "security",
       "description": "Size, type and path limits on uploaded files; never trust names or content types."}]),
    (r"\b(redis|memcached|ioredis|node-cache|lru-cache)\b", "cache",
     ["data_consistency", "race_conditions"],
     [{"id": "cache_invalidation", "name": "Cache invalidation", "family": "concurrency_data",
       "description": "When cached data goes stale and who is responsible for refreshing or evicting it."}]),
]


def project_dependency_blob(root: Path) -> str:
    parts: list[str] = []
    pj = read_json(root / "package.json", {})
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        parts += list((pj.get(key) or {}).keys())
    for name in ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "Gemfile", "go.mod",
                 "pom.xml", "build.gradle", "build.gradle.kts", "Cargo.toml"):
        p = root / name
        if p.exists():
            try:
                parts.append(p.read_text(errors="ignore"))
            except OSError:
                pass
    return "\n".join(parts).lower()


def cmd_concepts_scan(a, d: Path) -> int:
    root = project_root()
    blob = project_dependency_blob(root)
    if not blob.strip():
        print("no dependency manifests found (package.json, requirements.txt, pyproject.toml, go.mod, ...); nothing to scan")
        return 0
    concepts, aliases = effective_concepts(d)
    pend = proposals(d)
    relevant: list[str] = []
    candidates: list[dict] = []
    for pattern, label, rel, cands in SIGNALS:
        m = re.search(pattern, blob)
        if not m:
            continue
        print(f"signal: {label} (matched '{m.group(1)}')")
        for r in rel:
            if r in concepts and r not in relevant:
                relevant.append(r)
        for c in cands:
            if c["id"] not in concepts and c["id"] not in pend and c not in candidates:
                candidates.append(c)
    if not relevant and not candidates:
        print("no known signals found")
        return 0
    print("relevant existing concepts: " + (", ".join(relevant) or "(none)"))
    print("new concept candidates:     " + (", ".join(c["id"] for c in candidates) or "(none)"))
    if not a.write:
        print("(dry run: re-run with --write to save the relevance list and queue candidates as proposals)")
        return 0
    extras = read_json(overlay_path(), {"version": 1, "concepts": [], "aliases": {}})
    extras["relevant"] = relevant
    atomic_write(overlay_path(), json.dumps(extras, indent=2) + "\n")
    for c in candidates:
        append_jsonl(d / "proposed.jsonl", {"ts": now(), "source": "scan", "project": project_name(),
                                            "status": "pending", **c})
    print(f"saved relevance to {overlay_path()}; queued {len(candidates)} proposal(s) for review "
          "(concepts list --proposed, then concepts approve|reject)")
    return 0


# ----------------------------------------------------------------------------- cli

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("record")
    r.add_argument("--concept", required=True)
    r.add_argument("--task", required=True)
    r.add_argument("--activity", default="failure_reasoning")
    r.add_argument("--level", type=int, choices=[1, 2, 3, 4], required=True)
    r.add_argument("--hints", type=int, default=0)
    r.add_argument("--result", choices=RESULTS, required=True)
    r.add_argument("--verification", default="none")
    r.set_defaults(fn=cmd_record)

    sub.add_parser("summary").set_defaults(fn=cmd_summary)
    s = sub.add_parser("status")
    s.add_argument("--concept")
    s.set_defaults(fn=cmd_status)
    sub.add_parser("rebuild").set_defaults(fn=cmd_rebuild)
    sub.add_parser("where").set_defaults(fn=cmd_where)
    rs = sub.add_parser("reset")
    rs.add_argument("--yes", action="store_true", help="confirm the reset")
    rs.add_argument("--purge", action="store_true", help="delete instead of archiving")
    rs.set_defaults(fn=cmd_reset)

    c = sub.add_parser("concepts").add_subparsers(dest="ccmd", required=True)
    cl = c.add_parser("list")
    cl.add_argument("--brief", action="store_true")
    cl.add_argument("--proposed", action="store_true")
    cl.set_defaults(fn=cmd_concepts_list)
    cp = c.add_parser("propose")
    for flag in ("--id", "--name", "--family", "--description"):
        cp.add_argument(flag, required=True)
    cp.add_argument("--source", default="manual", choices=["mentor", "scan", "manual"])
    cp.set_defaults(fn=cmd_concepts_propose)
    ca = c.add_parser("approve")
    ca.add_argument("id")
    ca.add_argument("--merge-into")
    ca.add_argument("--to", choices=["project", "core"], default="project")
    ca.set_defaults(fn=cmd_concepts_approve)
    cr = c.add_parser("reject")
    cr.add_argument("id")
    cr.set_defaults(fn=cmd_concepts_reject)
    c.add_parser("sync").set_defaults(fn=cmd_concepts_sync)
    cal = c.add_parser("alias")
    cal.add_argument("old_id")
    cal.add_argument("new_id")
    cal.set_defaults(fn=cmd_concepts_alias)
    cs = c.add_parser("scan")
    cs.add_argument("--write", action="store_true")
    cs.set_defaults(fn=cmd_concepts_scan)

    args = ap.parse_args(argv)
    # Practice samples set ELL_REQUIRE_LOCAL_STORE=1 (in their committed .claude/settings.json) so a fresh
    # clone can never silently write trial evidence into the developer's real global profile.
    if os.environ.get("ELL_REQUIRE_LOCAL_STORE") == "1" and args.cmd != "where" and resolve_store()[1] == "global":
        print("error: this practice project must use a project-local learning store, but none is set up yet.\n"
              "  Run ./setup-samples.sh from the repo root (or: ./install.sh <this-dir> --force --local-store).",
              file=sys.stderr)
        return 2
    return args.fn(args, data_dir())


if __name__ == "__main__":
    sys.exit(main())
