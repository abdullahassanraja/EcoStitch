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

## Sprint 1 — complete

User approved Sprint 0 and authorized Model 01 integration. Subsequent Sprint 2 approval is recorded below.
Each item is 5%. Current: 20/20 = 100%.

- [x] Review the upload, persistence, UI and Model 01 package contract.
- [x] Verify/extract Model 01 checksum, mapping and frozen configuration.
- [x] Install compatible inference dependencies separately from the app.
- [x] Load the real model and verify original-image-coordinate inference.
- [x] Implement the persistent, lazy model worker client.
- [x] Implement segmentation quality checks and rembg fallback.
- [x] Implement immutable prediction persistence and owned assets.
- [x] Implement user corrections and immutable confirmation persistence.
- [x] Add owned prediction, regeneration, retrieval and confirmation APIs.
- [x] Enforce confirmation before downstream garment operations.
- [x] Connect the existing upload/project workflow to segmentation review.
- [x] Add category, strategy and uncertainty controls.
- [x] Add original-coordinate mask brush editing and reset.
- [x] Add confirmation, saved state and downstream UI gating.
- [x] Pass targeted inference, missing-weight and fallback tests.
- [x] Pass correction, concurrency, persistence and ownership tests.
- [x] Complete available browser review checks and real-photo inference; document automation limits.
- [x] Pass the AI V1 regression suite and dependency checks.
- [x] Verify original preservation and document actual evidence/limitations.
- [x] Commit/push Sprint 1 and complete the final sprint report.

Decisions: use a separate `.venv-model01` for CPU YOLO; keep app dependencies locked.
Frozen Model 01 fallback is rembg `u2net`; the original app's `u2netp` path is unchanged.
Package-held-out metrics are reported historical results, not reproduced integration metrics.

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

Sprint 1 final evidence: 117 AI tests passed in 166.627 seconds; original 95 tests passed again in 127.569 seconds. Both isolated environments pass pip check. Real YOLO and rembg inference, worker reuse, browser brush/category correction, fallback and confirmation were verified. Confirmation survived an AI server restart; live panel generation returned HTTP 200. Original main remains fba4479 with a clean worktree. API/web ports 8000, 8001, 8080 and 8081 returned HTTP 200. Browser automation upload/final checks timed out; authenticated API checks completed instead. No new accuracy metrics are claimed. See docs/SPRINT1_REPORT.md and docs/MODEL01_INTEGRATION.md. Sprint 2 has not started.

Follow-up: compact segmentation image layout requested by the user; duplicate preview hidden, responsive viewport height limits and stylesheet cache refresh added. Final browser visual check remains unavailable because automation times out.

## Sprint 2 — approved

User explicitly authorized Model 02B, landmark review and quick/ArUco/manual measurement. Work is on `ai-v1/sprint-2`. No Sprint 3 work is authorized.
Current: 20/20 = 100%. Each item is a completed 5% milestone.

- [x] Read context and record pending Sprint 1 visual verification.
- [x] Verify frozen Model 02B package checksum and essential schema.
- [x] Reuse isolated CPU environment and verify actual pose execution.
- [x] Implement class-specific segmentation-aligned geometric fallback.
- [x] Implement quick and manual measurement calculations.
- [x] Implement planar ArUco detection, transform and rejection checks.
- [x] Pass synthetic calibration tests after subpixel refinement.
- [x] Implement owned immutable prediction and correction persistence.
- [x] Add responsive landmark editor and server recalculation.
- [x] Verify saved real-garment Sprint 1 confirmation can generate panels in the browser.
- [x] Connect only visible measured regions to source panels and verify totals.
- [x] Verify drag/coordinate edits and confirmation flow in the browser.
- [x] Verify quick/manual and missing-marker UI handling.
- [x] Verify responsive review layout and downloadable marker.
- [x] Pass complete AI regression suite.
- [x] Rerun original regression without modifying original source/data.
- [x] Verify durable measurements through server restart and ownership boundaries.
- [x] Complete physical limitations and blocker report.
- [x] Verify final dependency/source isolation and save evidence.
- [x] Commit completed work and verify acceptance before declaring completion.

Evidence: `docs/runtime/model02-real-inference.json` contains actual repository-photo inference. Initial targeted run: 24/25 passed; perspective calibration returned 20.532 cm for a 20 cm synthetic span at 0.5 cm tolerance. OpenCV subpixel corner refinement fixed it; all 11 calibration tests passed without changing tolerances. New run logs are under ignored `docs/runtime/`. Native screenshot capture initially failed, but in-app browser access recovered and confirmed the saved shirt workflow reaches generated panels. Current responsive UI still needs a fresh check after server restart. No tape-measured garment images were supplied.

Browser evidence: current segmentation brush correction saved and entered landmark review; an actual drag changed Quick length 54.1 to 53.2 cm; manual input and missing-marker rejection passed. Phone viewport 390x844 shows the full image above controls. Confirmed visible-only source regions total 1926 cm2 with quantities [1,1,1], equal to the saved Quick area estimate. Original suite: 95 passed in 176.411s. Focused corrected tests: 27 passed in 51.440s. Final full suite is running. Marker attachment HTTP 200, browser download-event verification pending after blob download adjustment.

Final marker browser download succeeded to Downloads/ecostitch-5cm-marker (1).svg. Downloaded bytes match generated artwork, with A4 210mm x 297mm page size. Saved correction survived final server restart; downstream visible-only generation and all four application health endpoints returned HTTP 200. Browser was restored to the saved Quick confirmation.

Acceptance results: full AI suite passed 144 tests in 180.564s after explicit area-cache invalidation. Additional final measurement/recommendation/blueprint tests passed 43 tests in 86.659s, including measurement provenance propagation. Original suite passed 95 tests in 176.411s. Reusable actual Model 02B smoke passed with 8 applicable points (7 model, 1 geometric). Both dependency checks passed. Report: docs/SPRINT2_REPORT.md. No physical accuracy or hidden-fabric claim is made.

Completion reference: branch ai-v1/sprint-2, tag ai-v1-sprint2-complete. All software acceptance checks above are verified; tape-measured real garment validation remains unavailable. Sprint 3 has not started.

## Sprint 3 — approved

Current: 20/20 = 100%. Sprint 4 starts only after Sprint 3 acceptance passes.

- [x] Audit sprint context and frozen damage package
- [x] Verify/extract frozen weights, mapping and settings
- [x] Reuse isolated lazy worker transport
- [x] Run actual damage inference smoke
- [x] Clip class masks to confirmed garment coordinates
- [x] Implement editable damage masks and empty reviews
- [x] Implement overlap-safe union and physical clearance
- [x] Subtract damage from measured visible parts
- [x] Persist immutable predictions and confirmations
- [x] Enforce ownership and stale-revision checks
- [x] Invalidate downstream results on corrections
- [x] Add image-based damage review controls
- [x] Connect confirmation to pipeline progression
- [x] Test missing weights, empty output and inference errors
- [x] Test corrections, overlap and measured geometry
- [x] Test persistence, ownership and invalidation
- [x] Pass complete AI regression
- [x] Verify original regression and isolation
- [x] Complete visual checks, report and FYP evidence
- [x] Commit and push Sprint 3 acceptance checkpoint

Sprint 3 acceptance: full AI regression 160 passed / 401.994s; additional targeted damage tests 17 passed / 69.160s; original regression 95 passed / 160.277s. Real photo inference, add/erase, regeneration, explicit cleared-result review and usable panel progression verified in browser. Two immutable confirmations survived restart. Both dependency checks passed. No held-out/full-garment detector accuracy or physical damage ground truth was evaluated. Report: docs/SPRINT3_REPORT.md.

## Sprint 4 — approved after Sprint 3 acceptance

Current: 8/20 = 40%. No Sprint 5 work is authorized.

- [x] Audit frozen fabric package and exact feature contract
- [x] Verify and extract all exported artifact checksums
- [x] Prepare minimal compatible isolated inference dependencies
- [x] Load frozen CLIP and exported classifier without retraining
- [x] Verify exported RGB preprocessing and normalized embeddings
- [x] Run actual top-three fabric inference
- [x] Implement manual and unknown fallback on inference failure
- [x] Persist original predictions and separate confirmations
- [ ] Preserve upstream segmentation, landmarks and damage state
- [ ] Expose confirmed fabric to downstream consumers
- [ ] Add top-three scores and manual/unknown review UI
- [ ] Connect explicit fabric confirmation to pipeline progression
- [ ] Test lazy loading and frozen configuration
- [ ] Test score ordering, mappings and preprocessing
- [ ] Test missing-model manual and unknown paths
- [ ] Test corrections, ownership and persistence
- [ ] Pass complete AI regression suite
- [ ] Verify original regression and dependency isolation
- [ ] Complete browser acceptance, report and FYP evidence
- [ ] Commit and push Sprint 4 completion; stop before Sprint 5

PAUSED at the user's explicit request. No further implementation or Sprint 5 work is authorized by this pause. Sprint 3 is accepted and pushed at aab5d6c / ai-v1-sprint3-complete. Sprint 4 is a work-in-progress checkpoint, not accepted or complete.

Saved Sprint 4 evidence: all 17 exported artifact checksums verified; exact Transformers 4.57.1 and scikit-learn 1.6.1 installed only in the isolated inference environment; no prior package/version entry changed. Frozen preprocessing pixel checks passed. Actual offline CLIP/classifier inference succeeded with persistent worker reuse, 512 float32 normalized features and top-three appearance scores. Targeted fabric tests: 15 passed in 73.068s.

Implementation files for the fabric API, immutable persistence, manual/unknown fallback, independent upstream state, downstream material metadata and review UI are saved. Checklist items after 40% remain unchecked pending final review/verification, even where implementation is present. The final full AI regression, original regression and previous-model compatibility runs were in progress at pause and are not claimed passed. Their partial logs are retained under docs/runtime/sprint4-*. Browser verification was not completed (connection timed out). No Sprint 4 completion tag was created. Resume by inspecting this checkpoint and logs, rerunning incomplete checks, verifying the browser flow, and only then finishing acceptance/reporting. Original and AI app servers are left running.
