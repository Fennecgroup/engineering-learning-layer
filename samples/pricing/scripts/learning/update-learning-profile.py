#!/usr/bin/env python3
"""Learning profile store for the Engineering Learning Layer.

Evidence is appended to .learning/checkpoints.jsonl (append-only source of truth).
.learning/profile.json is derived from it. Status is computed here from the evidence,
never asserted by the model.

Usage:
  update-learning-profile.py record --concept C --task T --activity A --level 1-4 \
      --hints N --result {correct,correct_after_hint,partial,incorrect,skipped} \
      [--verification V]
  update-learning-profile.py summary     # compact text for the mentor prompt
  update-learning-profile.py status [--concept C]
  update-learning-profile.py rebuild     # recompute profile.json from the log
  update-learning-profile.py reset --yes [--purge]
                                         # clear all learning evidence. By default the old
                                         # files are moved to .learning/archive/<timestamp>/;
                                         # --purge deletes them instead

Override the data directory with ELL_LEARNING_DIR (used by tests).
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

RESULTS = ("correct", "correct_after_hint", "partial", "incorrect", "skipped")
CONCEPT_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")


def data_dir() -> Path:
    d = Path(os.environ.get("ELL_LEARNING_DIR", Path(__file__).resolve().parent.parent.parent / ".learning"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_events(d: Path) -> list[dict]:
    p = d / "checkpoints.jsonl"
    if not p.exists():
        return []
    events = []
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            print(f"warning: skipping corrupt line {i} in {p.name}", file=sys.stderr)
    return events


def derive_status(events: list[dict]) -> tuple[str, str]:
    """Return (status, confidence) from one concept's chronological events."""
    if not events:
        return "not_assessed", "none"
    scored = [e for e in events if e["result"] != "skipped"]  # skipped = no evidence
    if not scored:
        return "not_assessed", "none"

    def independent(e):  # solved without help, at application level or above
        return e["result"] == "correct" and e["hints"] == 0 and e["level"] >= 2

    independent_tasks = {e["task"] for e in scored if independent(e)}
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


def build_profile(events: list[dict]) -> dict:
    by_concept: dict[str, list[dict]] = {}
    for e in events:
        by_concept.setdefault(e["concept"], []).append(e)
    concepts = {}
    for c, evs in sorted(by_concept.items()):
        status, confidence = derive_status(evs)
        if status == "not_assessed":  # only skipped checkpoints: no evidence either way
            continue
        concepts[c] = {
            "status": status,
            "confidence": confidence,
            "attempts": len(evs),
            "hints_total": sum(e["hints"] for e in evs),
            "last_seen": evs[-1]["ts"],
            "reinforcement_due": status in ("introduced", "developing", "needs_reinforcement"),
            "evidence": [
                {k: e[k] for k in ("task", "activity", "level", "hints", "result", "verification")}
                for e in evs
            ],
        }
    return {"version": 1, "concepts": concepts}


def atomic_write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def write_profile(d: Path) -> dict:
    profile = build_profile(load_events(d))
    atomic_write(d / "profile.json", json.dumps(profile, indent=2) + "\n")
    return profile


def status_line(concept: str, entry: dict | None) -> str:
    if entry is None:
        return f"{concept}: not_assessed"
    return (f"{concept}: {entry['status']} (confidence {entry['confidence']}, "
            f"{entry['attempts']} attempt(s), {entry['hints_total']} hint(s))")


def cmd_record(a, d: Path) -> int:
    if not CONCEPT_RE.match(a.concept):
        print("error: --concept must be snake_case (a-z, 0-9, _)", file=sys.stderr)
        return 2
    if a.hints < 0:
        print("error: --hints must be >= 0", file=sys.stderr)
        return 2
    if a.result == "correct" and a.hints > 0:
        print("error: result 'correct' means no hints were used; use correct_after_hint", file=sys.stderr)
        return 2
    event = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "concept": a.concept, "task": a.task, "activity": a.activity,
        "level": a.level, "hints": a.hints, "result": a.result,
        "verification": a.verification,
    }
    with open(d / "checkpoints.jsonl", "a") as f:  # append-only log
        f.write(json.dumps(event) + "\n")
    profile = write_profile(d)
    print(status_line(a.concept, profile["concepts"].get(a.concept)))
    return 0


def cmd_summary(_a, d: Path) -> int:
    profile = build_profile(load_events(d))
    if not profile["concepts"]:
        print("No learning evidence yet (all concepts: not_assessed).")
        return 0
    for c, e in profile["concepts"].items():
        due = " [reinforce when relevant]" if e["reinforcement_due"] else ""
        print(f"- {c}: {e['status']}, confidence {e['confidence']}, hints {e['hints_total']}{due}")
    print("Concepts not listed are not_assessed (no evidence, not a gap).")
    return 0


def cmd_status(a, d: Path) -> int:
    profile = build_profile(load_events(d))
    if a.concept:
        print(status_line(a.concept, profile["concepts"].get(a.concept)))
    else:
        print(json.dumps(profile, indent=2))
    return 0


def cmd_rebuild(_a, d: Path) -> int:
    profile = write_profile(d)
    print(f"rebuilt profile.json: {len(profile['concepts'])} concept(s)")
    return 0


def cmd_reset(a, d: Path) -> int:
    if not a.yes:
        print("error: reset clears all learning evidence; re-run with --yes to confirm", file=sys.stderr)
        return 2
    targets = [p for p in (d / "checkpoints.jsonl", d / "profile.json") if p.exists()]
    if not targets:
        print("nothing to reset (no learning evidence found)")
        return 0
    if a.purge:
        for p in targets:
            p.unlink()
        print(f"deleted {len(targets)} file(s) from {d}")
        return 0
    dest = d / "archive" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest.mkdir(parents=True)
    for p in targets:
        shutil.move(str(p), str(dest / p.name))
    print(f"archived {len(targets)} file(s) to {dest} and cleared the profile")
    return 0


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
    rs = sub.add_parser("reset")
    rs.add_argument("--yes", action="store_true", help="confirm the reset")
    rs.add_argument("--purge", action="store_true", help="delete instead of archiving")
    rs.set_defaults(fn=cmd_reset)

    args = ap.parse_args(argv)
    return args.fn(args, data_dir())


if __name__ == "__main__":
    sys.exit(main())
