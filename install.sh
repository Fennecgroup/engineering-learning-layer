#!/usr/bin/env bash
# Install the Engineering Learning Layer into an existing project.
#
#   ./install.sh <target-dir> [--force] [--dry-run]
#
# Copies the mentor agent, skills and profile script; appends a marked block to the
# target's CLAUDE.md and .gitignore. Re-running is safe: files that already match are
# left alone, and files that differ are kept (with a warning) unless --force is given.
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/kit" && pwd)"
FORCE=0; DRY=0; TARGET=""

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    --dry-run) DRY=1 ;;
    -h|--help) sed -n '2,8p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "unknown option: $arg" >&2; exit 2 ;;
    *) [ -z "$TARGET" ] && TARGET="$arg" || { echo "only one target allowed" >&2; exit 2; } ;;
  esac
done

[ -n "$TARGET" ] || { echo "usage: $0 <target-dir> [--force] [--dry-run]" >&2; exit 2; }
[ -d "$TARGET" ] || { echo "error: $TARGET is not a directory" >&2; exit 1; }
TARGET="$(cd "$TARGET" && pwd)"
[ "$TARGET" != "$(dirname "$KIT")" ] || { echo "error: refusing to install into the kit repo itself" >&2; exit 1; }
command -v python3 >/dev/null || { echo "error: python3 is required (the profile script uses it)" >&2; exit 1; }

run() { [ "$DRY" -eq 1 ] && echo "  [dry-run] $*" || "$@"; }

copy_file() { # copy_file <src> <dest>
  local src="$1" dest="$2"
  if [ -e "$dest" ]; then
    if cmp -s "$src" "$dest"; then echo "  unchanged  ${dest#$TARGET/}"; return; fi
    if [ "$FORCE" -ne 1 ]; then echo "  SKIPPED    ${dest#$TARGET/} (differs; use --force to overwrite)"; return; fi
    echo "  overwrite  ${dest#$TARGET/}"
  else
    echo "  create     ${dest#$TARGET/}"
  fi
  run mkdir -p "$(dirname "$dest")"
  run cp "$src" "$dest"
}

# upsert_block <file> <begin> <end> <content-file> [comment-prefix-unused]
upsert_block() {
  local file="$1" begin="$2" end="$3" content="$4"
  local block; block="$(printf '%s\n%s\n%s\n' "$begin" "$(cat "$content")" "$end")"
  if [ -f "$file" ] && grep -qF "$begin" "$file"; then
    local current; current="$(awk -v b="$begin" -v e="$end" '$0==b{p=1} p{print} $0==e{p=0}' "$file")"
    if [ "$current" = "$block" ]; then echo "  unchanged  ${file#$TARGET/} (block)"; return; fi
    echo "  update     ${file#$TARGET/} (block)"
    [ "$DRY" -eq 1 ] && return
    local tmp blkfile; tmp="$(mktemp)"; blkfile="$(mktemp)"
    printf '%s\n' "$block" > "$blkfile"
    awk -v b="$begin" -v e="$end" -v bf="$blkfile" '
      $0==b {while ((getline line < bf) > 0) print line; skip=1; next}
      skip && $0==e {skip=0; next}
      !skip {print}' "$file" > "$tmp"
    cat "$tmp" > "$file"; rm -f "$tmp" "$blkfile"
  else
    echo "  append     ${file#$TARGET/} (block)"
    [ "$DRY" -eq 1 ] && return
    [ -s "$file" ] && [ "$(tail -c1 "$file" | wc -l)" -eq 0 ] && echo >> "$file"
    { [ -s "$file" ] && echo; printf '%s\n' "$block"; } >> "$file"
  fi
}

echo "Installing Engineering Learning Layer into $TARGET$([ "$DRY" -eq 1 ] && echo ' (dry run)')"

copy_file "$KIT/.claude/agents/learning-mentor.md" "$TARGET/.claude/agents/learning-mentor.md"
for skill in guided-build learning-check; do
  copy_file "$KIT/.claude/skills/$skill/SKILL.md" "$TARGET/.claude/skills/$skill/SKILL.md"
done
copy_file "$KIT/scripts/learning/update-learning-profile.py" "$TARGET/scripts/learning/update-learning-profile.py"
[ "$DRY" -eq 1 ] || chmod +x "$TARGET/scripts/learning/update-learning-profile.py" 2>/dev/null || true
copy_file "$KIT/templates/learning-README.md" "$TARGET/.learning/README.md"

GI_TMP="$(mktemp)"; printf '%s\n' '# Personal learning records stay local' '.learning/*' '!.learning/README.md' > "$GI_TMP"
upsert_block "$TARGET/.gitignore" "# >>> engineering-learning-layer" "# <<< engineering-learning-layer" "$GI_TMP"
rm -f "$GI_TMP"
upsert_block "$TARGET/CLAUDE.md" "<!-- ELL:BEGIN -->" "<!-- ELL:END -->" "$KIT/templates/CLAUDE.snippet.md"

cat <<EOF

Done. Next steps:
  1. Open the project in Claude Code and try:  /learning-check   or   /guided-build <task>
  2. Make sure CLAUDE.md lists your project's test command.
  3. Review the diff before committing (git -C "$TARGET" status).
EOF
