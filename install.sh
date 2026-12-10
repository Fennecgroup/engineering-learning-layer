#!/usr/bin/env bash
# Engineering Learning Layer installer. Two modes.
#
#   ./install.sh [--force] [--dry-run] [--claude-dir DIR] [--tool-dir DIR]
#       USER-LEVEL install, once per machine: skills + mentor into ~/.claude, script + core concepts into
#       ~/.config/engineering-learning-layer/bin. Available in every project. Re-run with --force to update.
#
#   ./install.sh <project-dir> [--force] [--dry-run] [--local-store] [--migrate]
#       Opt a PROJECT in: appends a marked block to its CLAUDE.md and .gitignore. Copies no tooling.
#       --local-store  keep learning evidence in <project>/.learning (practice samples), not the global store
#       --migrate      remove old per-project copies of the kit (from earlier versions) that would shadow the
#                      user-level skills
#
# Re-running is safe: identical files are left alone; files that differ are kept (with a warning) unless --force.
# Learning evidence is personal and global (~/.config/engineering-learning-layer/), never in a project repo.
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/kit" && pwd)"
FORCE=0; DRY=0; LOCAL=0; MIGRATE=0; TARGET=""
CLAUDE_DIR="${ELL_CLAUDE_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}}"
TOOL_DIR="${ELL_TOOL_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/engineering-learning-layer/bin}"

while [ $# -gt 0 ]; do
  case "$1" in
    --force) FORCE=1 ;;
    --dry-run) DRY=1 ;;
    --local-store) LOCAL=1 ;;
    --migrate) MIGRATE=1 ;;
    --claude-dir) shift; CLAUDE_DIR="${1:?--claude-dir needs a value}" ;;
    --tool-dir) shift; TOOL_DIR="${1:?--tool-dir needs a value}" ;;
    -h|--help) sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "unknown option: $1" >&2; exit 2 ;;
    *) [ -z "$TARGET" ] && TARGET="$1" || { echo "only one target allowed" >&2; exit 2; } ;;
  esac
  shift
done

command -v python3 >/dev/null || { echo "error: python3 is required" >&2; exit 1; }
SCRIPT="$TOOL_DIR/update-learning-profile.py"

run() { [ "$DRY" -eq 1 ] && echo "  [dry-run] $*" || "$@"; }

# place <src> <dest> [render]  - copy a kit file; "render" fills in the script path placeholder.
place() {
  local src="$1" dest="$2" render="${3:-}" tmp rel
  rel="${dest/#$HOME/~}"
  tmp="$(mktemp)"
  if [ -n "$render" ]; then
    python3 - "$src" "$tmp" "$SCRIPT" <<'PY'
import sys
src, out, script = sys.argv[1:4]
open(out, "w").write(open(src).read().replace("__ELL_SCRIPT__", script))
PY
  else
    cp "$src" "$tmp"
  fi
  if [ -e "$dest" ]; then
    if cmp -s "$tmp" "$dest"; then echo "  unchanged  $rel"; rm -f "$tmp"; return; fi
    if [ "$FORCE" -ne 1 ]; then echo "  SKIPPED    $rel (differs; use --force to overwrite)"; rm -f "$tmp"; return; fi
    echo "  overwrite  $rel"
  else
    echo "  create     $rel"
  fi
  if [ "$DRY" -ne 1 ]; then mkdir -p "$(dirname "$dest")"; cp "$tmp" "$dest"; fi
  rm -f "$tmp"
}

# upsert_block <file> <begin> <end> <content-file>
upsert_block() {
  local file="$1" begin="$2" end="$3" content="$4" rel="${1#$TARGET/}"
  local block; block="$(printf '%s\n%s\n%s\n' "$begin" "$(cat "$content")" "$end")"
  if [ -f "$file" ] && grep -qF "$begin" "$file"; then
    local current; current="$(awk -v b="$begin" -v e="$end" '$0==b{p=1} p{print} $0==e{p=0}' "$file")"
    if [ "$current" = "$block" ]; then echo "  unchanged  $rel (block)"; return; fi
    echo "  update     $rel (block)"
    [ "$DRY" -eq 1 ] && return
    local tmp blkfile; tmp="$(mktemp)"; blkfile="$(mktemp)"
    printf '%s\n' "$block" > "$blkfile"
    awk -v b="$begin" -v e="$end" -v bf="$blkfile" '
      $0==b {while ((getline line < bf) > 0) print line; skip=1; next}
      skip && $0==e {skip=0; next}
      !skip {print}' "$file" > "$tmp"
    cat "$tmp" > "$file"; rm -f "$tmp" "$blkfile"
  else
    echo "  append     $rel (block)"
    [ "$DRY" -eq 1 ] && return
    [ -s "$file" ] && [ "$(tail -c1 "$file" | wc -l)" -eq 0 ] && echo >> "$file"
    { [ -s "$file" ] && echo; printf '%s\n' "$block"; } >> "$file"
  fi
}

# ---------------------------------------------------------------- user-level install
if [ -z "$TARGET" ]; then
  echo "Installing Engineering Learning Layer for this user$([ "$DRY" -eq 1 ] && echo ' (dry run)')"
  for skill in guided-build learning-check concepts-refresh; do
    place "$KIT/.claude/skills/$skill/SKILL.md" "$CLAUDE_DIR/skills/$skill/SKILL.md" render
  done
  place "$KIT/.claude/agents/learning-mentor.md" "$CLAUDE_DIR/agents/learning-mentor.md" render
  place "$KIT/scripts/learning/update-learning-profile.py" "$SCRIPT"
  [ "$DRY" -eq 1 ] || chmod +x "$SCRIPT" 2>/dev/null || true
  place "$KIT/scripts/learning/core-concepts.json" "$TOOL_DIR/core-concepts.json"
  cat <<MSG

Done. Skills and mentor are now available in every project; restart any open Claude Code session.
Opt a project in with:  $0 <project-dir>
Update later with:      $0 --force
MSG
  exit 0
fi

# ---------------------------------------------------------------- project opt-in
[ -d "$TARGET" ] || { echo "error: $TARGET is not a directory" >&2; exit 1; }
TARGET="$(cd "$TARGET" && pwd)"
[ "$TARGET" != "$(dirname "$KIT")" ] || { echo "error: refusing to opt in the kit repo itself" >&2; exit 1; }

echo "Opting $TARGET in to the Engineering Learning Layer$([ "$DRY" -eq 1 ] && echo ' (dry run)')"
if [ ! -f "$SCRIPT" ]; then
  echo "  WARNING: user-level tooling not found at ${SCRIPT/#$HOME/~}. Run:  $0   (once per machine)" >&2
fi

LEGACY=(.claude/agents/learning-mentor.md .claude/skills/guided-build/SKILL.md .claude/skills/learning-check/SKILL.md
        .claude/skills/concepts-refresh/SKILL.md scripts/learning/update-learning-profile.py
        scripts/learning/core-concepts.json .learning/README.md)
found=()
for f in "${LEGACY[@]}"; do [ -e "$TARGET/$f" ] && found+=("$f"); done
if [ "${#found[@]}" -gt 0 ]; then
  if [ "$MIGRATE" -eq 1 ]; then
    for f in "${found[@]}"; do echo "  remove     $f (old per-project copy)"; [ "$DRY" -eq 1 ] || rm -f "$TARGET/$f"; done
    if [ "$DRY" -ne 1 ]; then
      for d in .claude/agents .claude/skills/guided-build .claude/skills/learning-check .claude/skills/concepts-refresh \
               .claude/skills scripts/learning scripts; do rmdir "$TARGET/$d" 2>/dev/null || true; done
    fi
  else
    echo "  WARNING: old per-project copies found (${found[*]}); they shadow the user-level skills. Re-run with --migrate to remove them." >&2
  fi
fi

GI_TMP="$(mktemp)"; printf '%s\n' '# Personal learning records and the local-store marker are never committed' '.learning/' > "$GI_TMP"
upsert_block "$TARGET/.gitignore" "# >>> engineering-learning-layer" "# <<< engineering-learning-layer" "$GI_TMP"
rm -f "$GI_TMP"
upsert_block "$TARGET/CLAUDE.md" "<!-- ELL:BEGIN -->" "<!-- ELL:END -->" "$KIT/templates/CLAUDE.snippet.md"

if [ "$LOCAL" -eq 1 ]; then
  if [ -e "$TARGET/.learning/.local" ]; then echo "  unchanged  .learning/.local"
  else echo "  create     .learning/.local (keeps evidence inside this project)"; run mkdir -p "$TARGET/.learning"; run touch "$TARGET/.learning/.local"; fi
fi

cat <<MSG

Done. Next steps:
  1. Make sure CLAUDE.md lists your project's test command.
  2. In Claude Code, run /concepts-refresh once to scan for relevant concepts (commit .claude/learning/concepts.json).
  3. Try /learning-check or /guided-build <task>. Review the diff before committing (git -C "$TARGET" status).
MSG
