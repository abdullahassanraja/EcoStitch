# EcoStitch AI V1

- Work only in this AI V1 worktree on `ai-v1/*`. Preserve the original sibling app.
- Current authorization: expand the product knowledge base with the requested families and active/planned validation gates. Prioritize simple geometry; unfinished clothing stays planned. Preserve existing overlay, damage avoidance and measurement provenance. No unrelated work, retraining or paid services.
- Sprint 0 prepares isolation. Obtain explicit Sprint 0 approval before Sprint 1.
- Sprints 3 and 4 are accepted. Sprint 5 software review is published; mobile acceptance is outstanding. Only the explicitly requested overlay/catalogue extension is authorized next.
- Reuse existing code and tests. Keep changes small, readable and scoped.
- Keep secrets, databases, uploads, generated files and weights out of Git.
- AI V1 uses API 8001, web 8081, `.venv/`, `.env` and `data/` inside this worktree.
- Original uses API 8000 and web 8080. Never point AI V1 at its database or uploads.
- Predictions and user confirmations must remain separate; no downstream generation before confirmation.
- Record real test results and decisions in PROGRESS.md. Never invent model performance.
- Report checklist progress at completed 5% milestones. Stop after each approved sprint.
