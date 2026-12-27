# Sprint 3 — AI-assisted damage review

Status: Sprint 3 acceptance passed on `ai-v1/sprint-3`. Sprint 4 may proceed after this checkpoint.

Frozen Model 03B YOLO11s-seg uses the exported 0.05 confidence, 0.7 NMS IoU, 640 image size, 300 max detections and retina masks. SHA-256: `a4a0e8ef00690546b241380f3355ad42f5611b0c38a732d7b3ad588e299c3672`. Classes are hole, stain, needle mark and missing yarn. The existing isolated CPU environment is reused without dependency changes or retraining.

Predicted masks are clipped to the confirmed garment in original image pixels. Raw masks and immutable model metadata are retained separately. The review screen supports per-class painting, erasing, reset, clear and regeneration. Inspection acknowledgement is mandatory even for no detections; missing/erroring inference offers manual review rather than pretending the model found clean fabric.

Confirmed class masks are unioned before area subtraction. Optional 0–5 cm clearance is applied in the confirmed planar measurement frame at 0.1 cm raster resolution, conservatively unioned with original damage and clipped to visible fabric. Quick and Manual scale limitations carry through. Usable part polygons, holes and areas are recomputed; downstream source panels use those confirmed visible usable regions without hidden back layers. Segmentation/measurement changes invalidate damage; damage edits invalidate generated panels, area totals and product selection. Owner checks, revision IDs and transactional saves reject stale changes. Original predictions and confirmation history remain separate.

## Tests and evidence

- Actual repository-shirt inference succeeded at 474 × 315: two low-confidence needle-mark suspicions (approximately 0.076 and 0.062). These are not verified defects or detector accuracy results.
- Initial targeted suite: 16 tests passed in 40.243 seconds. It covers overlapping regions, clearance, full/empty masks, clipping, invalid shapes/classes, explicit confirmation, add/remove corrections, missing weights, manual fallback, regeneration, immutable persistence, owner scope and upstream/downstream invalidation.
- Complete AI regression: 160 tests passed in 401.994 seconds. Original regression: 95 tests passed in 160.277 seconds. No failed or skipped tests in those runs. Final targeted run: 17 tests passed in 69.160 seconds, including all-mode projective clearance.
- Browser: actual model suspicions were shown on the full shirt image. Adding a hole reduced estimated usable area from 1,918.0 to 1,902.7 cm2; erasing reduced the exclusion. Inspection acknowledgement enabled confirmation, which generated three usable source regions totaling 1,902.71 cm2. These are Quick estimates on software test edits, not physical damage measurements.
- Logs/evidence: ignored `docs/runtime/sprint3-*` and `model03-real-inference.json`.

## Limitations and FYP evidence

The model was trained on fabric close-ups, and whole-garment performance is unverified. Low confidence intentionally exposes suspicions for review, including false alarms. This is not a damage-free guarantee. Hidden layers, folds and unseen defects are never added to usable area. Clearance inherits calibration/size-estimation uncertainty and raster resolution. Region boundaries and cutting suitability need human inspection; no physical accuracy or new held-out accuracy is claimed.

FYP evidence: modular isolated model transport, reusable storage/geometry, transparent manual fallback, explicit human decisions, overlap-safe usable-area calculations, ownership/revision safeguards, regression tests and versioned experimental evidence.

Changed files: `config/model03/*`, `scripts/setup_model03.py`, `scripts/model03_worker.py`, `app/services/model03_client.py`, `damage.py`, `damage_store.py`, `app/routers/damage.py`, scoped router/gating/invalidation and source-panel changes, `web/damage-review.js`, pipeline markup/styles/navigation, related test fixtures and `test/test_damage.py`, `AGENTS.md`, `PROGRESS.md`, and this report.

Setup: run `.venv/Scripts/python.exe scripts/setup_model03.py "path/to/03 - YOLO11s-Seg - Garment Damage Detection.zip"`, then the existing AI launcher. Owned GET `/garments/{id}/damage` and POST `/predict`, `/preview`, `/confirm` use the same prefix. Confirmation payload: `prediction_id`, per-class base64 PNG `masks` (empty dictionary explicitly means no damage), `clearance_cm`, `review_acknowledged`, `expected_confirmation_id`. Omitted masks reuse the prediction; stale IDs return 409.

Git completion reference: tag `ai-v1-sprint3-complete` on branch `ai-v1/sprint-3`.

Additional browser evidence: the saved correction reloaded, regeneration invalidated confirmation, clearing all masks restored the 1,926.0 cm2 Quick estimate, and explicit no-damage acknowledgement was required before continuing. Both correction and cleared-result confirmations remain in SQLite history, with the original prediction ID retained. No real garment damage ground truth or held-out accuracy evaluation was available/executed.

Final evidence: confirmation survived an isolated API restart, downstream totals matched usable area, original source stayed clean at fba4479 and both environment pip checks passed. Software acceptance passed; no new model accuracy or physical damage ground truth was available. Browser automation briefly timed out; the documented accessibility controls recovered and the visual workflow passed.
