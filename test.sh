#!/usr/bin/env bash
# Run all checks: kit tests, both installer modes (in temp dirs, never your real home), and for every sample:
# opt-in block in sync, no per-project kit copies, baseline passes, acceptance spec is red.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
fail=0
bad() { echo "  FAIL: $*" >&2; fail=1; }

echo "== kit tests"
PYTHONDONTWRITEBYTECODE=1 python3 -I -m unittest discover -s kit/tests 2>&1 | grep -E '^(Ran|OK|FAILED)'

echo "== installer: user-level"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
./install.sh --claude-dir "$tmp/claude" --tool-dir "$tmp/tool" >/dev/null
for f in claude/skills/guided-build/SKILL.md claude/skills/learning-check/SKILL.md claude/skills/concepts-refresh/SKILL.md \
         claude/agents/learning-mentor.md tool/update-learning-profile.py tool/core-concepts.json; do
  [ -f "$tmp/$f" ] || bad "missing $f"
done
grep -rq "__ELL_SCRIPT__" "$tmp/claude" && bad "unfilled script placeholder in installed skills"
again="$(./install.sh --claude-dir "$tmp/claude" --tool-dir "$tmp/tool")"
echo "$again" | grep -qE "create|overwrite|SKIPPED" && bad "second run was not idempotent"
(cd "$tmp" && ELL_LEARNING_DIR="$tmp/store" python3 -I "$tmp/tool/update-learning-profile.py" where >/dev/null) || bad "installed tool does not run"
echo "  ok"

echo "== installer: project opt-in and migration"
proj="$tmp/proj"; mkdir -p "$proj/.claude/skills/guided-build" "$proj/scripts/learning"
touch "$proj/.claude/skills/guided-build/SKILL.md" "$proj/scripts/learning/update-learning-profile.py"
printf '# App\n' > "$proj/CLAUDE.md"
./install.sh "$proj" --tool-dir "$tmp/tool" >/dev/null 2>&1
[ -f "$proj/.claude/skills/guided-build/SKILL.md" ] || bad "legacy copy removed without --migrate"
./install.sh "$proj" --tool-dir "$tmp/tool" --migrate >/dev/null 2>&1
[ -e "$proj/.claude/skills/guided-build/SKILL.md" ] && bad "--migrate left a legacy copy"
[ -e "$proj/scripts/learning" ] && bad "--migrate left an empty scripts/learning"
grep -q "ELL:BEGIN" "$proj/CLAUDE.md" || bad "opt-in block missing"
[ "$(grep -c 'ELL:BEGIN' "$proj/CLAUDE.md")" -eq 1 ] || bad "opt-in block duplicated"
[ -d "$proj/.claude/skills" ] && bad "project got tooling it should not have"
echo "  ok"

for dir in samples/*/; do
  name="$(basename "$dir")"
  echo "== sample: $name"
  cp -R "$dir." "$tmp/s-$name/" 2>/dev/null || { mkdir -p "$tmp/s-$name"; cp -R "$dir." "$tmp/s-$name/"; }
  ./install.sh "$tmp/s-$name" --tool-dir "$tmp/tool" --local-store >/dev/null 2>&1
  cmp -s "$dir/CLAUDE.md" "$tmp/s-$name/CLAUDE.md" && cmp -s "$dir/.gitignore" "$tmp/s-$name/.gitignore" \
    && echo "  opt-in block in sync" || bad "opt-in block out of date: run ./setup-samples.sh"
  { [ -d "$dir/.claude/skills" ] || [ -d "$dir/.claude/agents" ] || [ -d "$dir/scripts/learning" ]; } \
    && bad "sample carries kit copies: run ./setup-samples.sh" || true

  if (cd "$dir" && npm run test:baseline --silent >/dev/null 2>&1); then echo "  baseline tests pass"
  else bad "baseline tests fail"; fi

  if [ -n "$(git status --porcelain -- "$dir/src" "$dir/tests")" ]; then
    echo "  (red-spec check skipped: uncommitted work in $dir src or tests, probably a trial in progress)"
  elif (cd "$dir" && npm test --silent >/dev/null 2>&1); then bad "acceptance spec is already green (expected red)"
  else echo "  acceptance spec is red (as intended)"; fi
done

[ "$fail" -eq 0 ] && echo "all checks passed" || { echo "CHECKS FAILED" >&2; exit 1; }
