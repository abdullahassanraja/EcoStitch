# EcoStitch AI V1

- Work only in this AI V1 worktree on `ai-v1/*`. Preserve the original sibling app.
- Current authorization: Sprint 7 local Qwen3-1.7B/Ollama stitching guides, reviewed stored English recipes, strict validation, on-request caching/fallback and laptop evaluation. Preserve original app and completed pipeline; no training, paid APIs or later modules.
- Sprint 0 prepares isolation. Obtain explicit Sprint 0 approval before Sprint 1.
- Sprint 6 is approved. Sprint 7 is explicitly authorized. Stop after Sprint 7 without new authorization.
- Reuse existing code and tests. Keep changes small, readable and scoped.
- Keep secrets, databases, uploads, generated files and weights out of Git.
- AI V1 uses API 8001, web 8081, `.venv/`, `.env` and `data/` inside this worktree.
- Original uses API 8000 and web 8080. Never point AI V1 at its database or uploads.
- Predictions and user confirmations must remain separate; no downstream generation before confirmation.
- Record real test results and decisions in PROGRESS.md. Never invent model performance.
- Report checklist progress at completed 5% milestones. Stop after each approved sprint.
