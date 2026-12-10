#!/usr/bin/env bash
# Run all checks: kit tests, then for every sample: it carries the current kit, its baseline
# tests pass, and its acceptance spec is red (a sample whose spec is already green is broken).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "== kit tests"
PYTHONDONTWRITEBYTECODE=1 python3 -I -m unittest discover -s kit/tests 2>&1 | grep -E '^(Ran|OK|FAILED)'

fail=0
for dir in samples/*/; do
  name="$(basename "$dir")"
  echo "== sample: $name"
  tmp="$(mktemp -d)"
  cp -R "$dir." "$tmp/"
  ./install.sh "$tmp" --force >/dev/null
  if ! diff -r -x node_modules -x .learning -x CLAUDE.md -x .gitignore "$dir" "$tmp" >/dev/null \
     || ! cmp -s "$dir/CLAUDE.md" "$tmp/CLAUDE.md" || ! cmp -s "$dir/.gitignore" "$tmp/.gitignore"; then
    echo "  OUT OF DATE: run ./install.sh $dir --force" >&2; fail=1
  else
    echo "  kit in sync"
  fi
  rm -rf "$tmp"

  if (cd "$dir" && npm run test:baseline --silent >/dev/null 2>&1); then echo "  baseline tests pass"
  else echo "  BASELINE TESTS FAIL" >&2; fail=1; fi

  if (cd "$dir" && npm test --silent >/dev/null 2>&1); then
    echo "  ACCEPTANCE SPEC IS ALREADY GREEN (expected red)" >&2; fail=1
  else echo "  acceptance spec is red (as intended)"; fi
done

[ "$fail" -eq 0 ] && echo "all checks passed" || { echo "CHECKS FAILED" >&2; exit 1; }
