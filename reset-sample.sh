#!/usr/bin/env bash
# Reset a sample project for a fresh trial.
#
#   ./reset-sample.sh <sample-name | --all> [--yes] [--dry-run] [--purge-learning] [--ref <git-ref>]
#
# 1. Restores samples/<name>/ to the files in git (default ref: HEAD) and removes untracked files in it.
#    Anything uncommitted in that sample is discarded.
# 2. Clears the learning state in samples/<name>/.learning (archived by default; --purge-learning deletes).
#
# Samples: see the samples/ folder. Tip: run trials without committing their output (or on a branch).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

YES=0; DRY=0; PURGE=0; REF=HEAD; NAMES=()
while [ $# -gt 0 ]; do
  case "$1" in
    --yes) YES=1 ;;
    --dry-run) DRY=1 ;;
    --purge-learning) PURGE=1 ;;
    --ref) shift; REF="${1:?--ref needs a value}" ;;
    --all) NAMES=($(ls samples)) ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "unknown option: $1" >&2; exit 2 ;;
    *) NAMES+=("$1") ;;
  esac
  shift
done

[ "${#NAMES[@]}" -gt 0 ] || { echo "usage: $0 <sample-name | --all> [options]; samples: $(ls samples | tr '\n' ' ')" >&2; exit 2; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "error: not a git repository" >&2; exit 1; }
git rev-parse --verify --quiet "$REF^{commit}" >/dev/null || { echo "error: unknown git ref: $REF" >&2; exit 1; }
for n in "${NAMES[@]}"; do
  [[ "$n" =~ ^[a-z0-9-]+$ ]] || { echo "error: invalid sample name: $n" >&2; exit 2; }
  [ -d "samples/$n" ] || { echo "error: no such sample: $n (have: $(ls samples | tr '\n' ' '))" >&2; exit 1; }
  git cat-file -e "$REF:samples/$n" 2>/dev/null || { echo "error: $REF has no samples/$n" >&2; exit 1; }
done

for n in "${NAMES[@]}"; do
  dir="samples/$n"
  echo "== $n"
  echo "Changes that will be discarded (relative to $REF):"
  if [ -n "$(git status --short -- "$dir")" ] || [ -n "$(git diff --name-only "$REF" -- "$dir")" ]; then
    git status --short -- "$dir"
    git diff --name-status "$REF" -- "$dir" | sed 's/^/  vs ref: /'
  else echo "  (none)"; fi
  echo "Learning state in $dir/.learning:"
  if [ -e "$dir/.learning/checkpoints.jsonl" ] || [ -e "$dir/.learning/profile.json" ]; then
    ls "$dir/.learning/checkpoints.jsonl" "$dir/.learning/profile.json" 2>/dev/null | sed 's/^/  /'
  else echo "  (none)"; fi
done

[ "$DRY" -eq 1 ] && { echo "(dry run: nothing changed)"; exit 0; }

if [ "$YES" -ne 1 ]; then
  [ -t 0 ] || { echo "error: not a terminal; pass --yes to confirm" >&2; exit 1; }
  read -r -p "Reset ${NAMES[*]} and its learning state? [y/N] " ans
  [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { echo "aborted"; exit 1; }
fi

LEARN_ARGS=(reset --yes); [ "$PURGE" -eq 1 ] && LEARN_ARGS+=(--purge)
for n in "${NAMES[@]}"; do
  dir="samples/$n"
  git restore --source="$REF" --staged --worktree -- "$dir"   # tracked files
  git clean -fdq -- "$dir"                                    # untracked files (ignored ones are kept)
  ELL_LEARNING_DIR="$PWD/$dir/.learning" python3 -I "$dir/scripts/learning/update-learning-profile.py" "${LEARN_ARGS[@]}"
  echo "Reset $n to $REF."
done
echo "Start a new Claude session from the sample folder for the next trial."
