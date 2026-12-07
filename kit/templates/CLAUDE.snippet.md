## Engineering Learning Layer
- Delivery speed is preserved: a checkpoint never blocks shipping. Checkpoints inform review; CI and human review approve code.
- Use `/guided-build` for feature work and `/learning-check` to challenge an existing diff.
- The `learning-mentor` subagent is read-only. The parent session relays its question; the mentor never answers for the developer.
- At most **two** questions per checkpoint. Skip (`no_checkpoint_needed`) when the change is routine and the profile shows strong evidence.
- Record each checkpoint with `python3 -I scripts/learning/update-learning-profile.py record ...` (see the skills). Records live in `.learning/`, are gitignored, and must never be committed or pasted into PRs.
- Absence of evidence is not a knowledge gap: "not_assessed" is a valid state.
- Test command for checkpoints: see the project's commands above (the skills run it before a checkpoint).
