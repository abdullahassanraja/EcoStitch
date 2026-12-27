# AI V1 progress

## Sprint 0 — isolation and preservation

Each checked item is 5%. Current: 20/20 = 100% after the Sprint 0 commit and push.

- [x] Inspect repository, Git state and existing instructions.
- [x] Inspect backend, configuration, storage and existing tests.
- [x] Review pending documentation and exclude private runtime inputs.
- [x] Commit and push current version to GitHub main (`fba4479`).
- [x] Publish checkpoint tag `checkpoint/pre-ai-v1`.
- [x] Create branch `ai-v1/sprint-0` and separate `EcoStitch-ai-v1` worktree.
- [x] Create a separate Python virtual environment.
- [x] Install and verify the existing backend dependencies.
- [x] Create an independent environment configuration without copied credentials.
- [x] Configure separate SQLite, uploads and generated files.
- [x] Record the four downloaded integration packages without loading models.
- [x] Run and record the original backend regression suite.
- [x] Run and record the AI V1 backend regression suite.
- [x] Verify original API on 8000.
- [x] Verify original web app on 8080.
- [x] Verify AI V1 API on 8001 and web app on 8081.
- [x] Verify database, asset and browser-session isolation.
- [x] Complete concise workspace instructions and launch documentation.
- [x] Verify original source unchanged and private/model files ignored.
- [x] Commit/push Sprint 0 and record the final report (tag `ai-v1-sprint0-complete`).

## Decisions

- Original repository: `../EcoStitch-main`, branch `main`.
- Stable checkpoint: `fba4479`, pushed before any AI V1 application changes.
- Existing uncommitted files were six documentation files; reviewed and committed as requested.
- The initial Python launcher error came from sandbox access restrictions, not a missing interpreter.
- Original Python 3.11.9 works with approved execution outside the sandbox.
- Reuse the existing unittest suite. Logs and dependency snapshots live in ignored `docs/runtime/sprint0/`.
- Do not copy real user data or `.env` secrets. Downloaded model packages remain outside the worktree.
- The web app has hardcoded API origins; AI V1 needs one central API configuration.
- Cookies are scoped by host, not port; AI V1 must use different session/OAuth cookie names.

## Sprint 1 — pending approval

Not started. Do not integrate any of the four downloaded models during Sprint 0.

## Baseline evidence

- Original regression: 95 tests passed in 60.384 seconds.
- Original API /health on 8000 and web on 8080: HTTP 200.
- Baseline exact dependency replay failed: installed rembg 2.0.85 requires NumPy >=2.3 but the original environment contains NumPy 1.26.4. Original app regression still passes; its environment is unchanged.
- Isolated installation uses rembg 2.0.65 and OpenCV 4.11.0.86 with NumPy 1.26.4 / ONNX Runtime 1.18.0; pip check passed.
- AI V1 regression: 95 tests passed in 145.412 seconds. No failed or skipped tests reported.
- AI V1 API 8001 and web 8081 are healthy; browser landing/sign-in checks passed with no captured console errors.
- Live checks passed for distinct session cookies, separate SQLite/files, and AI V1 upload ownership. Original users/garments/mockup records had identical before/after digests.
- The initial launcher readiness timeout was caused by first-time pymatting/Numba compilation. Child processes stayed running; compilation finished and the API became healthy. The launcher now allows a longer cold start.
- The compatible package versions are frozen in `requirements-sprint0.lock.txt`.
- Final report: `docs/SPRINT0_REPORT.md`. Sprint 1 requires explicit user approval.
