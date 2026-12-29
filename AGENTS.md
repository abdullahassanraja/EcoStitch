# EcoStitch AI V1

- Work only in this AI V1 worktree on `ai-v1/*`. Preserve the original sibling app.
- Current authorization: Sprint 10 independent virtual try-on using the official FASHN VTON 1.5 Hugging Face Space. Inspect/test actual hosted inference before integration; stop and report if unavailable or quota-limited. No personal-photo transmission without clear consent, local weights, training, paid services or unrelated changes. Keep new large files and test environments on E:.
- Sprint 0 prepares isolation. Obtain explicit Sprint 0 approval before Sprint 1.
- Sprint 10 is directly authorized. Preserve completed work and stop after Sprint 10; do not infer authorization for unrelated sprints.
- Reuse existing code and tests. Keep changes small, readable and scoped.
- Keep secrets, databases, uploads, generated files and weights out of Git.
- AI V1 uses API 8001, web 8081, `.venv/`, `.env` and `data/` inside this worktree.
- Original uses API 8000 and web 8080. Never point AI V1 at its database or uploads.
- Predictions and user confirmations must remain separate; no downstream generation before confirmation.
- Record real test results and decisions in PROGRESS.md. Never invent model performance.
- Report checklist progress at completed 5% milestones. Stop after each approved sprint.
