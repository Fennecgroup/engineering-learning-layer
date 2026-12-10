#!/usr/bin/env bash
# Reset the sample project for a fresh trial.
#
#   ./reset-sample.sh [--yes] [--dry-run] [--purge-learning] [--ref <git-ref>]
#
# 1. Restores sample/ to the files in git (default ref: HEAD) and removes untracked files in it.
#    Anything uncommitted in sample/ is discarded.
# 2. Clears the learning state in sample/.learning (archived by default; --purge-learning deletes).
#
# Tip: run trials without committing their output, or on a branch, so HEAD stays pristine.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

YES=0; DRY=0; PURGE=0; REF=HEAD
while [ $# -gt 0 ]; do
  case "$1" in
    --yes) YES=1 ;;
    --dry-run) DRY=1 ;;
    --purge-learning) PURGE=1 ;;
    --ref) shift; REF="${1:?--ref needs a value}" ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "error: not a git repository" >&2; exit 1; }
git rev-parse --verify --quiet "$REF^{commit}" >/dev/null || { echo "error: unknown git ref: $REF" >&2; exit 1; }
git cat-file -e "$REF:sample" 2>/dev/null || { echo "error: $REF has no sample/ directory" >&2; exit 1; }

echo "Sample changes that will be discarded (relative to $REF):"
if [ -n "$(git status --short -- sample)" ] || [ -n "$(git diff --name-only "$REF" -- sample)" ]; then
  git status --short -- sample
  git diff --name-status "$REF" -- sample | sed 's/^/  vs ref: /'
else
  echo "  (none)"
fi
echo "Learning state in sample/.learning:"
ls sample/.learning/checkpoints.jsonl sample/.learning/profile.json 2>/dev/null | sed 's/^/  /' || true
[ -e sample/.learning/checkpoints.jsonl ] || [ -e sample/.learning/profile.json ] || echo "  (none)"

[ "$DRY" -eq 1 ] && { echo "(dry run: nothing changed)"; exit 0; }

if [ "$YES" -ne 1 ]; then
  [ -t 0 ] || { echo "error: not a terminal; pass --yes to confirm" >&2; exit 1; }
  read -r -p "Reset sample and learning state? [y/N] " ans
  [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { echo "aborted"; exit 1; }
fi

# 1. Source files: restore tracked files and remove untracked ones (ignored files are kept).
git restore --source="$REF" --staged --worktree -- sample
git clean -fdq -- sample

# 2. Learning state
LEARN_ARGS=(reset --yes); [ "$PURGE" -eq 1 ] && LEARN_ARGS+=(--purge)
ELL_LEARNING_DIR="$PWD/sample/.learning" python3 -I sample/scripts/learning/update-learning-profile.py "${LEARN_ARGS[@]}"

echo "Sample reset to $REF. Start a new Claude session from sample/ for the next trial."
