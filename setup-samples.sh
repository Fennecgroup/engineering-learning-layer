#!/usr/bin/env bash
# Set up the practice samples (run once after cloning, and after changing kit/templates).
# Opts each sample in (CLAUDE.md/.gitignore block), creates its per-user local learning store, and removes
# any old per-project kit copies. Requires the user-level install first:  ./install.sh
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
for dir in samples/*/; do
  ./install.sh "$dir" --force --local-store --migrate 2>&1 | sed "s#^#[$(basename "$dir")] #" | grep -E "create|remove|update|append|SKIPPED|WARNING" || true
done
echo "Samples ready. Evidence from trials stays inside each sample's .learning/ (gitignored)."
