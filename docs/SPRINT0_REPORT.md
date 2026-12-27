# Sprint 0 report

Status: Sprint 0 acceptance checks passed. Sprint 1 has not started and requires explicit approval.

## Preservation

- Original application code and environment remain unchanged.
- GitHub `main`: `fba4479`; tag: `checkpoint/pre-ai-v1`.
- Separate worktree: `EcoStitch-ai-v1`, branch `ai-v1/sprint-0`.
- Six pre-existing documentation files were reviewed, committed and pushed to preserve the current repository.

## Changes in the AI V1 worktree

- `Start-AI-V1.ps1`, `.env.ai-v1.example`: separate launch and environment configuration.
- `web/runtime-config.js`, `web/index.html`, `web/app.js`, `web/auth.js`, `web/impact.js`: API port 8001 and visible browser-tab identity.
- `app/services/auth_service.py`, `app/routers/auth.py`: configurable session and OAuth cookie names.
- `.gitignore`: exclude model weights and generated outputs.
- `AGENTS.md`, `PROGRESS.md`, `docs/AI_V1_SETUP.md`: scope, setup and measurable checklist.
- `docs/model_packages.json`: locations, file inventories and SHA-256 digests of all four downloaded packages; no models loaded.
- `scripts/check_sprint0.py`: live API/web/session/database/upload isolation checks.
- `requirements-sprint0.lock.txt`: exact package versions for the independently installed environment.

## Validation

- Original regression suite: **95 passed**, 60.384 seconds.
- Original API 8000 and web 8080: HTTP 200; landing page and sign-in dialog verified in browser.
- JavaScript syntax checks: modified scripts passed `node --check`.
- PowerShell launcher syntax: passed.
- AI V1 `pip check`: no broken requirements found.
- AI V1 regression suite: **95 passed**, 145.412 seconds; no failures or skips reported.
- Live isolation: APIs 8000/8001 and web pages 8080/8081 healthy; distinct cookies, database records and uploaded files verified. Original user/garment/mockup record digests were unchanged during these checks.
- AI V1 landing page/sign-in verified in browser, with no captured console errors. Google sign-in is disabled as expected without copied credentials.
- An initial launcher readiness timeout occurred during first-time pymatting/Numba compilation. Processes were left running and became healthy; the cold-start timeout was extended. The dependency replay attempt also failed before the compatible environment was installed. Both setup issues were resolved; they are not regression-test failures.

Detailed local logs: ignored `docs/runtime/sprint0/`.

## Limitations and readiness

The original installed environment has a declared rembg/NumPy dependency conflict despite passing regression tests. It is preserved unchanged. AI V1 uses rembg 2.0.65/OpenCV 4.11.0.86 with NumPy 1.26.4 and ONNX Runtime 1.18.0; its independent environment passes dependency and regression checks. The first cold start can take several minutes to generate compilation caches.

Google OAuth and email are disabled in AI V1 until independently configured. No Flutter/mobile build or email delivery test has been run. No YOLO/CLIP model loading, retraining or performance reproduction was attempted. Synthetic isolation fixtures remain only in ignored AI V1 data.

FYP evidence supported: version control and reproducibility, modular configuration, regression testing, authentication/data isolation, and documented limitations. No rubric score is claimed.

Git reference for this sprint: branch `ai-v1/sprint-0`, tag `ai-v1-sprint0-complete` (the commit containing this report). Original GitHub main remains at `fba4479`.

Ready for Sprint 0 review. Next-sprint approval remains pending; no garment segmentation service or later AI module was integrated.
