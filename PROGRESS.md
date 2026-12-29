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

Current: 20/20 = 100%. No Sprint 5 work is authorized.

- [x] Audit frozen fabric package and exact feature contract
- [x] Verify and extract all exported artifact checksums
- [x] Prepare minimal compatible isolated inference dependencies
- [x] Load frozen CLIP and exported classifier without retraining
- [x] Verify exported RGB preprocessing and normalized embeddings
- [x] Run actual top-three fabric inference
- [x] Implement manual and unknown fallback on inference failure
- [x] Persist original predictions and separate confirmations
- [x] Preserve upstream segmentation, landmarks and damage state
- [x] Expose confirmed fabric to downstream consumers
- [x] Add top-three scores and manual/unknown review UI
- [x] Connect explicit fabric confirmation to pipeline progression
- [x] Test lazy loading and frozen configuration
- [x] Test score ordering, mappings and preprocessing
- [x] Test missing-model manual and unknown paths
- [x] Test corrections, ownership and persistence
- [x] Pass complete AI regression suite
- [x] Verify original regression and dependency isolation
- [x] Complete browser acceptance, report and FYP evidence
- [x] Commit and push Sprint 4 completion; stop before Sprint 5

Final acceptance evidence: all 17 exported artifact checksums and exact preprocessing verified; actual local CLIP/classifier inference reused one worker and returned normalized 512-float32 features. Targeted fabric suite: 15 passed / 73.068s. Resumed complete AI regression: 176 passed / 522.563s. Resumed original regression: 95 passed / 135.410s. Previous-model actual inference compatibility and both dependency checks passed; no existing inference-package version changed.

Browser acceptance passed: ranked scores, supported manual selection, regeneration, explicit Unknown confirmation, usable-panel progression, 390x844 phone layout and saved-state reload after server restart. Current raw prediction and segmentation/measurement/damage confirmation IDs remained unchanged. Owned downstream data exposes Unknown with composition_verified=false. Original main remains clean at fba4479; API/web ports 8000/8080 and 8001/8081 returned HTTP 200. Private data, weights and generated evidence remain local and ignored.

Work was paused at user request and saved as 5cbb311, then explicitly resumed. Interrupted runs are not counted; final results above come from completed resumed runs. Report and changed-file inventory: docs/SPRINT4_REPORT.md. Evidence: docs/runtime/sprint4-* and artifacts/model04-smoke/. No new held-out or physical-composition accuracy was evaluated. Stop after Sprint 4; no Sprint 5 modules are authorized.

## Hybrid panel improvement — approved scope only

Current: 16/20 = 80%. No subsequent sprint is authorized.

- [x] Audit relevant geometry, rendering and ownership contracts
- [x] Capture the existing real-shirt panel layout
- [x] Define stable templates for all five garment classes
- [x] Align cuts to reviewed anchors with geometric fallback
- [x] Clip partitions to confirmed segmentation and usable damage mask
- [x] Preserve holes, irregular edges and disconnected components
- [x] Extract real photograph texture and physical measurement provenance
- [x] Persist immutable proposals/corrections with stale-revision protection
- [x] Implement boundary/label correction and explicit confirmation gate
- [x] Verify all five templates and rotation against synthetic truth
- [x] Verify dimensions, texture, exclusions and non-overlapping packing
- [x] Verify correction persistence, ownership and dependency invalidation
- [x] Finish 80/20 desktop preview and mobile stacking
- [x] Verify real-shirt preview and interactive corrections in browser
- [x] Save desktop/mobile before-and-after evidence
- [ ] Pass full AI regression suite
- [x] Pass original regression and verify original source unchanged
- [ ] Complete scoped review and final report
- [ ] Commit and push the panel improvement branch
- [ ] Verify saved acceptance state and remote Git reference

Initial targeted run: 10/12 passed. A floating-point ceil added a transparent texture row; pixel-centre mapping and extent rounding corrected. The second failure was a test URL missing /local, corrected to the existing route. Final rerun pending. Evidence is local under docs/runtime/hybrid-*; screenshot evidence uses the repository sample shirt only.

Targeted final geometry/API run: 14 passed in 122.768s, including synthetic perspective dimensions and texture pixel truth. Additional saved sleeveless-category coverage added for the final suite. Original regression: 95 passed in 140.110s; original worktree remains clean. Browser: corrected the real-shirt sleeve boundary, saved it, reloaded it and verified recomputed area with unchanged upstream reviews. Desktop 1280x720 shows full preview and all main actions; phone 390x844 stacks the preview and controls without horizontal overflow. Screenshots: docs/evidence/hybrid-panels/. Initial full AI run exposed legacy fixture assumptions about the added confirmation stage; fixtures now explicitly exercise that gate and retain their missing-source scenario. Final full AI run pending.

## Panel page UI only — latest scope

Panel-generation and fabric work are paused at the user's request. This update changes only panel-page HTML/CSS: compact 80/20 desktop preview/sidebar, stacked layout below 900 px, a contained controls card with persistent main actions, advanced label/reset controls under Part settings, readable unit toggles and white text on black export controls. Added a stylesheet cache version. No backend, model or other screen was changed in this UI-only update.

Verification: JavaScript syntax checks passed; updated CSS is served by the AI web server with HTTP 200. Fresh visual verification is blocked because local browser access is unavailable for this chat. Earlier screenshots do not represent this latest UI revision. Changes are saved locally; the paused hybrid implementation is not declared complete or pushed.

Panel UI preference updated: equal 50/50 desktop columns, 28 px spacing and the same open controls/heading treatment as the measurement review page. Preview stays contained; below 700 px, image and controls stack. This supersedes the earlier 80/20 UI preference. Only panel-page HTML/CSS changed; generation work remains paused. Browser verification remains unavailable.

## Professional Pattern View / Cutting View — approved

Current: 16/20 = 80%. Preserve the 50/50 review layout. No unrelated sprint.

- [x] Audit V0 templates and current cutting contracts
- [x] Map templates for all five categories and neutral IDs
- [x] Adapt confirmed dimensions with explicit size/proportion fallbacks
- [x] Implement recognizable parametric pattern outlines
- [x] Sample texture only from usable garment pixels
- [x] Clip uniformly repeated texture into illustrative templates
- [x] Add owner-scoped presentation assets/API
- [x] Keep illustrative geometry out of cutting stock and recommendations
- [x] Implement hover measurement/name/ID inspector
- [x] Support tap and keyboard inspection
- [x] Preserve equal desktop columns and responsive stacking
- [x] Make view purpose and dimension provenance explicit
- [x] Pass five-category geometry/dimension tests
- [x] Pass texture/color/background/exclusion tests
- [x] Pass ownership and unchanged-feasibility tests
- [ ] Pass complete AI regression
- [x] Pass original regression and source isolation
- [ ] Verify/capture desktop/mobile browser views for five classes
- [ ] Save final report and rendered evidence
- [x] Commit, push and verify remote reference

Browser screenshot blocker: cua_repl reports local browser access unavailable for this chat. Fresh UI screenshots/hover/responsive visual acceptance cannot be claimed. Generated renderer exports will be labeled as exports, not screenshots. The preceding hybrid full suite completed 192 tests / 611.287 s successfully; the final revision-race focused run passed 17 / 103.747 s. Those are historical baseline results, not this new Pattern View regression.

Focused acceptance: 13 Python tests passed / 25.143 s. Four Node DOM-event tests passed (hover details, tap/focus/arrows/Escape, units, error fallback and asset reload); these are not browser screenshots or visual acceptance. Five synthetic-textile renderer exports and one actual repository-shirt renderer export are saved under docs/evidence/pattern-view/. Actual API evidence proves identical source fingerprint, recommendations and cutting confirmation before/after Pattern View generation. Explicit stock guards reject illustrative pieces. Original regression passed 95 / 110.891 s, with its source worktree unchanged. Final complete AI regression is running on the frozen implementation. Earlier superseded partial runs are excluded from acceptance totals.

### Front/back and bodice refinement
Implemented separate illustrative front/back pieces for all five classes, distinct back necklines and trouser rises, taller V0-proportioned Quick dress fallback, paired rows and Fit entire sheet/zoom controls. Unseen back appearance remains unverified and never increases actual stock. Regenerated all five renderer exports and actual repository-shirt export. Latest focused Python: 15 passed / 21.983 s; Node interaction tests: 5 passed. Prior complete Pattern View suite: 206 passed / 628.356 s, before this refinement. Live API confirms unchanged cutting fingerprint, confirmation and recommendations. Browser checks paused at user request; request access after design readiness. Final full refinement regression, browser screenshots and publication remain pending; not 100% accepted.

### Compact panel presentation — latest screenshot feedback
Reduced template spacing/margins and increased the fitted pattern preview to 480 px. Removed cursor-following and native SVG title tooltips; hover/tap/focus update only the fixed inspector. Cutting View now sizes its canvas to actual piece aspect ratios, removes duplicated tiny in-canvas captions, and retains readable dimensions in the legend. PDF backing canvas retains labels/dimensions. No cutting coordinates, areas, confirmations or recommendation inputs changed.
Verification: 15 focused Python tests passed / 19.371 s; 5 Node interaction tests passed, including no pointermove tooltip handler. Live actual-shirt API preserved cutting fingerprint, recommendations and confirmation. Native Edge desktop check on the user's saved sleeveless dress showed both updated views and the fixed inspector. Initial screenshot captured the foreground Codex window rather than Edge and is excluded from evidence; subsequent native screenshots showed the correct page. Mobile and all-five browser visual acceptance remain pending. Original application untouched.

### Cutting View aspect-ratio correction — all categories
Replaced independent browser width/height constraints with a single uniform display scale computed from the canvas intrinsic dimensions, available column width and viewport height. ResizeObserver handles column/mobile changes; window resize handles height changes. The same fitting applies in boundary-edit mode, preserving pointer-to-mask coordinates. Removed the conflicting Cutting View maximum-height cap and updated asset cache versions. No measurement, texture, mask or cutting-stock data changed.
Verification: JavaScript syntax and diff checks passed. Seven Node tests passed, including category-layout aspect ratios for both tops, trousers, sleeved/sleeveless dresses at desktop, phone and short-window sizes; portrait/landscape editor and hidden-tab handling; existing Pattern View interactions. These are automated layout calculations, not fresh browser screenshots. Browser must reload to receive pattern4 assets.

### Plain Pattern View — latest user preference
Supersedes the fabric-textured Pattern View presentation. All five categories now show plain white template pieces with clean outlines, IDs, dimensions and the existing fixed inspector. The browser no longer downloads any photo texture assets for Pattern View; generated pattern PNGs/sheets are plain too. Cutting View retains the actual photograph texture and confirmed usable geometry. Asset versions updated to pattern5. Seven Node tests passed, including no texture fetching/image nodes and the Cutting View aspect-ratio cases. Focused Python result follows below.
Plain renderer acceptance: 15 focused Python tests passed / 25.680 s. Plain PNG evidence regenerated for all five classes; no physical accuracy claim.

## Sprint 5 — recommendation review/completion (new explicit authorization)

Current: 15/20 = 75%. Stop before Sprint 6. This authorization supersedes the historical stop-before-Sprint-5 statements above. Preserve plain source Pattern View and photograph-backed Cutting View.

- [x] Audit existing implementation and absent Sprint 5 report
- [x] Trace analysis/review/recommendation entry gates
- [x] Store reusable three-family product panel library
- [x] Record shapes, sizes, quantities, allowance edges and requirements
- [x] Apply confirmed fabric policy with explicit unknown/manual checks
- [x] Reuse actual damage-excluded geometry and conservative containment
- [x] Add small pouch and pocket-tote sizes without relaxing fit rules
- [x] Make primary confirmation/continue action reach recommendations
- [x] Display plain target product panels separately from source material
- [x] Guard selection against source fingerprint and review revision changes
- [x] Pass focused catalogue/material/damage/no-fit tests
- [x] Verify live API selection, blueprint and unchanged source persistence
- [x] Pass authentication/ownership checks with expanded library
- [x] Pass original regression and verify original source is clean
- [x] Pass Node target rendering, fixed inspector and aspect-ratio checks
- [ ] Pass final complete AI regression
- [ ] Verify final desktop positive selection workflow
- [ ] Verify final mobile/narrow workflow
- [ ] Finalize report, screenshots and limitations
- [ ] Commit, push and verify the remote review reference

Existing recommendations were present but easy to miss behind panel confirmation and a secondary button. The main action now confirms actual cutting regions and opens recommendations; reopened confirmed projects show View product recommendations. Client confirmation no longer regenerates source panels. The selected product shows only target patterns; source placement visualization/export is hidden for this stage. Legacy APIs are retained.

The first real trouser browser check reached recommendations automatically and honestly showed no fit: about 2,675 cm² did not guarantee 22 cm-wide required pieces inside 18–19 cm-wide legs. In response to the user's request, added small pouch (12×10 cm cut pieces) and pocket tote (14×18 cm cut bodies, 4×22 cm handles). All use 1 cm seam allowances and the same conservative checks. Three families / six size variants are stored in config/product_panels.json.

Actual completed checks: 6 focused library tests / 0.359 s before the new narrow-stock case; 8 blueprint/selection tests / 48.366 s before small-size expansion; 13 auth/ownership tests / 16.885 s with expanded library; 8 Node renderer/interaction tests / 337.305 ms; original 95 tests / 111.989 s, clean fba4479. Final full AI suite includes the expanded sizes and new narrow-stock case and is running; earlier interrupted run is excluded. It exposed an old authentication fixture's assumption that the former catalogue always gave a candidate; expanded sizes now pass the unchanged assertions.

Live repository-shirt test-account API returned regular pouch, pocket tote and small pouch. Small-pouch selection and blueprint persisted with identical actual source panels and upstream confirmation IDs. Evidence: docs/evidence/sprint5/live-api.json. Initial desktop no-fit screenshot is historical, before smaller variants: docs/evidence/sprint5/desktop-no-fit.png.

Browser limitation: local in-app browser bridge unavailable; native Edge no-fit flow was inspected. Both native windows later reported minimized; the user explicitly chose to verify updated desktop/mobile selection manually. No further browser control until requested. Final positive/browser screenshots and user confirmation remain pending. Report: docs/SPRINT5_REPORT.md.
Expanded-size actual garment check: the confirmed denim trousers (2,674.71 cm² source / 2,407.24 cm² after 10% reserve) pass geometry for pocket_tote and small_pouch. Larger variants remain excluded. Evidence: docs/evidence/sprint5/real-trousers-small-sizes.json; service-level, not a new browser screenshot.

### Sprint 5 software review snapshot
Final complete AI regression: 215 passed / 485.997 s. Final focused library tests: 7 passed / 1.583 s. Node UI tests: 8 passed / 504.998 ms. User manually confirmed the updated product selection works. Original regression remains 95 passed / 111.989 s with clean fba4479. Report finalized with actual evidence and explicit missing mobile/positive screenshots. Checklist now 18/20 = 90% before publication: full AI, desktop confirmation and report complete; publication and separate mobile acceptance remain. Review reference will be ai-v1-sprint5-review. No 100% mobile acceptance claim.

The user then explicitly requested a 50/50 target-pattern/source-placement overlay and additional shorts, child's shirt and vest templates. This newly authorized extension will follow the Sprint 5 review snapshot; do not treat it as authorization for unrelated stitching, retraining or later modules.

### Sprint 5 review publication
Published d231cfb on origin/ai-v1/hybrid-panels and tag ai-v1-sprint5-review. Sprint 5 checklist is 19/20 = 95%: only separate mobile acceptance remains unverified. User confirmed the updated product selection works. No 100% claim is made.

## Product/source overlay + clothing prototypes — explicit follow-up

User requested equal target-panel/source-placement windows and shorts, child's shirt and vest products. This overrides the previous stop-before-source-overlay restriction only for this requested extension; no unrelated stitching, training or later feature is authorized. Browser control remains deferred to the user's manual check.

Implemented: equal desktop windows / stacked narrow layout; white target patterns; real confirmed blue source contours and holes; green numbered target cut shapes; readable assignments; rotation and mirror-pair transforms; three structured clothing prototypes generated from V0-style outlines with approximate outward allowances. Existing conservative rectangle packing encloses every target shape; no fit checks relaxed or hidden source layers added. Clothing size/fit remains unvalidated and visibly labelled as prototype. Incorrect rectangular PDFs for shaped garments are explicitly rejected; existing rectangle exports preserved.

Focused checks: 3 geometry tests / 0.136 s; 7 catalogue/material/narrow-stock tests / 0.807 s; 8 blueprint/persistence/export tests / 94.776 s; 9 Node renderer/interaction tests / 812.890 ms. Live pocket-tote API source geometry and reviews unchanged. Three clothing outline renderer exports inspected and saved (not screenshots). Full new AI regression is running. Report: docs/PRODUCT_OVERLAY_REPORT.md; evidence: docs/evidence/product-overlay/.

Overlay extension checklist: 15/20 = 75% (implementation/focused acceptance complete; no browser completion claim).
- [x] Confirm explicit follow-up scope and save Sprint 5 review
- [x] Reuse existing V0-style fit/layout renderer
- [x] Implement equal target/source desktop windows
- [x] Implement narrow-screen stacking CSS
- [x] Render actual target cut outlines and seam references
- [x] Render actual source contours and excluded holes
- [x] Match stable numbered target/source assignments
- [x] Transform rotated/mirrored outlines in physical coordinates
- [x] Add shorts prototype
- [x] Add child's shirt prototype
- [x] Add vest prototype
- [x] Verify approximate outward allowances and normalized outlines
- [x] Pass target/source renderer interaction tests
- [x] Pass selection/blueprint and safe legacy export checks
- [x] Verify live API persistence with unchanged source data
- [ ] Pass complete new AI regression
- [ ] Verify final desktop appearance manually/in browser
- [ ] Verify final narrow/mobile appearance manually/in browser
- [ ] Finalize extension report and evidence
- [ ] Commit/push and verify remote extension reference

### Overlay extension final software verification
Complete AI regression: 218 passed / 770.295 s. Final Node renderer/interaction run: 9 passed / 376.061 ms. JavaScript syntax and patch checks pass. Original sibling worktree remains clean. Implementation and automated acceptance are complete; no weights, dependencies or original source were modified. Report finalized in docs/PRODUCT_OVERLAY_REPORT.md with actual tests, renderer exports and live API evidence. Checklist advances to 17/20 = 85% (full regression and report complete). Fresh desktop/mobile visual checks remain unexecuted at the user's choice; do not claim 100%. Publishing review tag ai-v1-product-overlay-review on ai-v1/hybrid-panels. Stop after this explicitly authorized extension.
Published overlay implementation: b12329e0d20cb5cd33af363f183dd9dc25e987bd. Remote branch ai-v1/hybrid-panels and tag ai-v1-product-overlay-review both verified at that SHA; worktree clean after publication. Checklist 18/20 = 90%: only final desktop and mobile visual acceptance remain outstanding. User requested completion; code, tests, report and publication are finished. No further feature work started.

## Product knowledge-base expansion — latest authorization
Implemented all 40 requested families plus retained child's shirt: 43 size entries (12 active / 31 planned), representing 10 active / 31 planned families. Existing six rectangular size entries retained; added flat placemat, coaster, table runner, woven scarf, bookmark and patch specifications. Unvalidated shorts/vest/child-shirt outlines retained as planned; all other unfinished entries have explicit pending dimensions/allowances, supplies, difficulty, material and stretch metadata.

Activation now fails closed through product_library.py. Planned, incomplete, unsupported shapes, prototype and unverified stretch requirements cannot reach recommendations or selection. Stale saved planned selections reject reopening. White target patterns, source overlay, real damage holes, physical source constraints and measurement provenance preserved. Active means geometry-specification reviewed, not physically sewn/fit-certified. No physical or protective-performance results fabricated. Oven mitt stays planned.

Actual tests: 34 targeted Python tests passed (7 catalogue gate, 7 existing catalogue/material, 3 retained outline, 8 blueprint/export, 1 planned/stale API, 8 recommendation regression); 9 Node UI tests passed. Full unrelated suite not repeated; previous full baseline remains 218 passed. Live API on repository-shirt test project returned feasible new coasters/bookmarks/patches, no planned candidates and identical saved source data. Twelve white renderer exports saved under docs/evidence/catalogue/ (not screenshots). Original sibling source is clean. Report and activated/planned summary: docs/CATALOGUE_EXPANSION_REPORT.md.

Catalogue checklist: 18/20 = 90%; audit, metadata, requested family coverage, retained/simple templates, active/planned gates, material/stretch policies, damage-aware fit, white rendering, persistence/API regression, source isolation, live API and report/evidence complete. Remaining: commit/push and remote verification. No browser control requested or physical certification claimed.
Catalogue expansion publication verified: 670cc4622c6e5fd1966d715febc7e25eed5d5545 on origin/ai-v1/hybrid-panels and tag ai-v1-catalogue-expansion-review. Both worktrees clean at verification. Catalogue task 20/20 = 100% for the requested knowledge-base expansion, activation policy, scoped testing, report and publication. This does not claim physical product certification or complete earlier outstanding browser checks.

## Updated Sprint 6 — approved catalogue/cutting/mockup scope

Sprint 5 is approved. Sprint 6 adds reviewed original-photograph placements, real patch extraction, one reusable OpenCV mockup engine, explicit cutting confirmation and measurement-aware exports. Stop before stitching-guide integration. All 40 requested families remain in the knowledge base; 12 active sizes across 10 simple families have working original scene mappings, while 31 unverified entries remain planned. Protective/fitted/stretch-dependent designs stay deferred. No model retraining, paid services, new dependencies or original-app changes.

Current Sprint 6: 18/20 = 90% before publication.
- [x] Audit relevant catalogue, packing, geometry and export contracts
- [x] Preserve catalogue active/planned and material/stretch gates
- [x] Define original blank scenes for all 12 active sizes
- [x] Reuse verified Sprint 5 stock placements and target IDs
- [x] Map component centimetres to original photograph via confirmed homography
- [x] Reject any extracted pixel outside confirmed usable source masks
- [x] Validate numeric source/X/Y/rotation corrections and non-overlap
- [x] Support alternative packing with preserved last-valid result on failure
- [x] Display actual labelled fabric patches on white
- [x] Render product components from those real patches with perspective, masks, shadows and stitches
- [x] Persist immutable original/corrected preview lineage and separate confirmation
- [x] Bind records to source/reviews/selection/templates and enforce ownership/stale-write guards
- [x] Export reviewed A4/Letter layouts with photograph, provenance, allowances, assembly references and print check
- [x] Gate physical masters to confirmed ArUco scale; Quick/manual export estimated overviews only
- [x] Pass full AI regression (235 tests / 911.670 s)
- [x] Pass full original regression (95 / 140.955 s; clean sibling source)
- [x] Verify desktop and 375×667 mobile-emulation flow with screenshots
- [x] Finalize report, live evidence and final focused refinements
- [ ] Commit and push Sprint 6
- [ ] Verify remote reference and saved final state

Final focused cutting/API/perspective/PDF run: 12 passed / 62.610 s; final export-race test: 1 passed / 11.265 s. Final Node UI/render/interaction run: 12 passed / 435.394 ms. Full AI suite ran before the narrow final lineage/specification/PDF-scope refinements; those changes were covered by the final focused checks rather than a fabricated second full-suite result. Source fixture texture pixels, all product quantities/mappings, mask/damage rejection, perspective truth, rotated/alternate layouts, persistence, ownership, invalidation, confirmation and PDF paper/scope handling verified. No physical sewing or measurement-accuracy result claimed.

Browser: minimized-window/embedded-bridge blockers resolved when the user restored regular Edge. Observed real garment selection, original-photo overlay, extracted patches, illustrative mockup, explicit review and A4 download prompt. Invalid X=400 edit was rejected, last confirmed layout/export retained, original input X=8 restored. Desktop and iPhone SE emulation 375×667 show equal desktop columns and mobile stacking/controls. Developer tools closed and desktop restored. Physical phone test not performed.

Evidence: docs/evidence/sprint6/ contains inspected browser screenshots, 12 original blank scenes, all-size synthetic pixel-truth renders, real repository-shirt pouch/tote overlays/patches/mockups, both PDF papers and mapping/provenance manifests. Renderer exports are distinct from screenshots. Live API extraction/PDF examples are regenerated against final export rules. Report: docs/SPRINT6_REPORT.md. Quick/manual remain estimates; mockups are illustrative 2.5D composites, not physically verified drape, seam matching or sewn appearance.
Final packaging check: Sprint 6 PDF evidence is marked binary in scoped .gitattributes to prevent Windows line-ending conversion from corrupting PDF offsets. All four staged PDF hashes match the generated files byte-for-byte. Final stale-export guard passed 1 / 11.265 s. No unresolved test or browser blocker remains.

### Sprint 6 publication and completion
Published implementation 56729e7bcb234557a1aa74d1ff04602fff35876c to origin/ai-v1/hybrid-panels and tag ai-v1-sprint6-review; both remote SHAs verified. Worktree clean at verification; original sibling clean. All 20/20 Sprint 6 checklist items complete = 100% software/representative browser acceptance. AI app is running on 8001/8081. Full suites: 235 AI + 95 original; final focused checks: 12 + 1 export-race; Node UI: 12. Desktop and 375×667 emulated-mobile evidence saved. No physical sewing, phone-device or measurement-accuracy claim. Stop now; no stitching-guide integration started.

## Sprint 7 — stitching guides (in progress)
User authorized local Qwen3-1.7B installation; all new large downloads, model files and temporary test data must stay on E: because C: has about 300 MB free. Original Python environment and sibling application remain unchanged.

Checklist: 19/20 = 95%; publication verified, browser acceptance deferred to user.
- [x] Audit confirmed cutting and catalogue contracts
- [x] Create stored English recipes for all 10 active families / 12 sizes
- [x] Lock dimensions, supplies, quantities and assembly sequence
- [x] Validate structured reviewed-wording selections
- [x] Require current cutting confirmation and ownership
- [x] Persist revision-bound guides and validated cache
- [x] Test unavailable/invalid/timeout/low-memory fallback
- [x] Pass focused API/cache/invalidation tests (9 / 25.634 s)
- [x] Verify on-request UI interactions
- [x] Verify shared heavy-inference exclusion
- [x] Install official Ollama onto E:
- [x] Download qwen3:1.7b onto E:
- [x] Measure actual local inference latency
- [x] Measure actual local model RAM and unloading
- [x] Compare stored and actual personalized guide preservation
- [ ] Verify representative browser workflow
- [x] Run complete AI regression suite
- [x] Run original regression suite
- [x] Finalize report, setup instructions and evidence
- [x] Commit, push and verify remote reference

### Sprint 7 verification and local-model result
Checklist advances to 18/20 = 90%: all implementation, installation, actual latency/RAM/preservation checks, full regressions and report/evidence are complete. Remaining: commit/push/remote verification and browser acceptance. User explicitly chose automated checks and will verify the UI; no screenshots or 100% visual claim.

Official signed Ollama 0.40.26 installed on E:. qwen3:1.7b downloaded into E:\EcoStitch-local\models (digest 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7). Downloads/temp/logs/raw evaluation are on E:; no Python packages changed. Only the newly installed idle Ollama GUI was closed, leaving local API service; existing user work and original app were preserved.

Actual cold offline CPU diagnostic: 34.140 s, 929 prompt / 164 output tokens, thinking disabled, 4 threads, 2048 context / 384 output cap. Sampled aggregate Ollama/runner peak resident 1473.78 MB; private committed peak 1755.39 MB (63 samples). Seven steps, order, locked dimensions/quantities/layout facts and supplies preserved; model unloaded, /api/ps empty. Diagnostic-only memory-floor override was confined to a separate process; production retains its 2500 MB guard. Live app correctly fell back with about 1216 MB available. Stored guide HTTP 1.124 s; cache hit 0.709 s. Recommend stored default; actual LLM sample is not a sewing/readability study.

Full AI regression: 248 passed / 806.341 s. Original: 95 / 113.375 s, clean sibling. Final focused: 10 / 57.824 s, covering final tip/tool/cache refinements after full run began. Node: 14 / 276.308 ms; JavaScript syntax passed. Evidence and limitations: docs/SPRINT7_REPORT.md, docs/STITCHING_SETUP.md and docs/evidence/sprint7/. No physical sewing validation or later sprint work.

### Sprint 7 publication
Implementation ad06cf10b6b241beb1f14517e0072cc335da6203 published and verified on origin/ai-v1/hybrid-panels and tag ai-v1-sprint7-review. Sprint 7 software and automated/evaluated acceptance complete; 19/20 = 95%, with user desktop/mobile verification deliberately outstanding. AI API release startup and new route verified; original API and both frontends return HTTP 200. No subsequent sprint started. Final report: docs/SPRINT7_REPORT.md.

## Sprint 10 — independent hosted virtual try-on
Directly authorized by the user. Gate: successful real inference on the official fashn-ai/fashn-vton-1.5 Space is required before integration. Existing try-on service currently stores private owner-scoped preparation images and truthfully reports generation unavailable. No core pipeline modifications are authorized.

Current checklist: 3/20 = 15%.
- [x] Audit AGENTS/PROGRESS and existing try-on service/router/tests
- [x] Inspect official Space source/runtime and Gradio API contract
- [x] Prepare isolated E: client and official paired demo images; submit one real test
- [ ] Receive and visually inspect a real generated output
- [ ] Record working endpoint, configuration, latency and availability
- [ ] Implement modular hosted adapter after successful gate
- [ ] Implement explicit external-photo consent
- [ ] Reuse upload/select/category inputs
- [ ] Add responsive before/after generation interface
- [ ] Implement nonblocking queued/processing/completed/failed states
- [ ] Handle image/category validation
- [ ] Handle quota/timeout/unavailable/invalid responses with limited retries
- [ ] Persist results and support save/download
- [ ] Enforce owner/project access
- [ ] Test hosted adapter and failure paths
- [ ] Pass relevant integration/UI tests
- [ ] Verify desktop/mobile workflow
- [ ] Pass full regression and original preservation checks
- [ ] Finalize report and genuine evidence
- [ ] Commit/push and verify references

Official runtime reports RUNNING, zero-a10g; Space revision a5c2a51f8f982b641a339cf228999de01db0dcaa. Endpoint /try_on accepts category tops/bottoms/one-pieces, garment_photo_type model/flat-lay, num_timesteps, guidance_scale, seed and segmentation_free. Server fixes num_samples=1. Probe uses paired example 3 supplied by the official demo, tops/flat-lay, 20 steps, guidance 1.5, seed 42, segmentation-free true. No private user photographs or credentials supplied. gradio_client 2.7.2 installed only in E:\EcoStitch-local\sprint10-env; application environments unchanged. Raw metadata/source/API/probe files and demo assets are under E:\EcoStitch-local\sprint10. No application integration before the gate passes.

## Dashboard and Green Meter redesign

Replaced the floating navigation with a desktop sidebar and mobile menu. The dashboard shows three saved-project and impact figures, real garment thumbnails, readable statuses and direct project actions. Green Meter shows stored contribution totals, dates and weight provenance. Completion and impact calculations remain in the existing API.

Verified in Edge on the signed-in workspace: dashboard thumbnails and totals, My Projects, continuing a saved garment into mask review, Green Meter history and theme switching. Captured desktop before and after views locally. The before image shows the lower dashboard. The requested exact-width matrix is pending because the shared browser switched to another active tab during viewport setup. Local regression results: 24 JavaScript and 8 Python tests passed. The sidebar discovers the locally integrated Sprint 10 try-on entry when present in the checkout.

## AI V1 upcycling workflow redesign

Nine compact stages now use a saved-project timeline. Actual-fabric review stays mandatory, with a reversible flag for the previous Cutting View. Products, Preview and Finish use the existing verified recommendations, cutting, sewing and completion services. Active inference and preview requests show task-specific loading feedback and rotating tips. The panel review tracks the initiating garment and revision, so a previous project's response cannot advance the current one.

Regression results: 24 JavaScript UI tests, 263 AI V1 backend tests and 95 V0 backend tests passed. A short Windows temporary path resolved the initial fixture path-length failure. Isolated Edge verified all five categories through recommendations and the short-sleeve path through completion and saved-project recovery. Captures cover both themes at 1366 × 768, 1920 × 1080 and 390 × 844. See [the workflow report](docs/UPCYCLING_UX_REPORT.md) for Edge evidence, limits and the Git checkpoint `refs/checkpoints/before-upcycling-ux`.

### Compact upcycling follow-up

The collapsible sidebar contains account, theme and sign-out controls. Upload shows Continue and in-image Retry after selection. Review copy and dialogs were simplified, recommendations use a 1% reserve, and cutting prefers lower, left-aligned placements when geometry permits. Preview offers a revision-checked photo overlay. Completion shows the saved Green Meter weight. AI V1 runs at web 8081 and API 8001, including the default Google callback.
