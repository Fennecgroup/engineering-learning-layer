# .learning/

Private, local learning evidence. Everything here except this README is gitignored.

- `checkpoints.jsonl` — append-only log of mentor checkpoint outcomes (source of truth)
- `profile.json` — derived from the log by `scripts/update-learning-profile.py` (safe to delete; `rebuild` recreates it)

Do not commit these files or paste their contents into PRs.
