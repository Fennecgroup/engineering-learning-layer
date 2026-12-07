#!/usr/bin/env bash
# Run all checks: kit tests, sample tests, and that sample/ carries the current kit.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "== kit tests"
PYTHONDONTWRITEBYTECODE=1 python3 -I -m unittest discover -s kit/tests

echo "== installer: sample is in sync with kit"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp -R sample/. "$tmp/"
./install.sh "$tmp" --force >/dev/null
if ! diff -r -x node_modules -x .learning -x CLAUDE.md -x .gitignore sample "$tmp" >/dev/null \
   || ! cmp -s sample/CLAUDE.md "$tmp/CLAUDE.md" || ! cmp -s sample/.gitignore "$tmp/.gitignore"; then
  echo "sample/ is out of date: run ./install.sh sample --force" >&2; exit 1
fi
echo "in sync"

echo "== sample baseline tests (retry.test.ts is the red PAY-142 spec, excluded)"
(cd sample && npm run test:baseline --silent)
echo "all checks passed"
