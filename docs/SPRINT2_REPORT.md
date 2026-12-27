# Sprint 2 — landmark and measurement integration

Status: Sprint 2 software acceptance checks passed; completed work published on `ai-v1/sprint-2`, tag `ai-v1-sprint2-complete`. Sprint 3 has not started.

## Delivered scope

Frozen Model 02B runs in the existing isolated CPU environment. Class-specific essential landmarks use segmentation-aligned geometric fallback for missing or unreliable points. The new review screen supports drag and coordinate corrections, automatic recalculation, Quick / Accurate / Manual measurement modes, explicit confirmation and saved-project reload.

ArUco uses the downloadable 5 cm ID 23 marker, physical print/plane confirmation, planar homography and reliability rejection checks. Visible garment parts, transformed polygons, dimensions and mask area are saved with calibration and immutable correction history. Segmentation changes invalidate dependent measurements. Source panels use visible regions only; hidden back layers are not counted, and fitting excludes segmented holes.

## Verified evidence

- Model 02B checksum verified: `960f86e9d1a31aedeb3144169707f8bf7cb96a8a04aec96b7a83ebcde40d062b`.
- Actual repository shirt inference succeeded at 474 × 315; seven of eight applicable reviewed anchors used model output, with one geometric fallback in the live review. This demonstrates execution, not landmark accuracy.
- Current Sprint 1 layout visually verified on the real shirt photo. Brush erasing, confirmation and transition into landmark review worked.
- Actual browser drag changed the displayed Quick length from 54.1 to 53.2 cm. Manual software inputs 60 × 80 cm produced recalculated output; they were test inputs, not physical ground truth.
- Missing-marker Accurate mode rejected the real shirt photo and offered Quick/Manual. The 390 × 844 phone layout showed the complete image above controls. Saving corrected Quick landmarks generated three visible source regions totaling 1,926 cm² in this software test; this remains a size-template estimate, not measured area.
- Original regression: 95 tests passed in 176.411 seconds. Original main remains unchanged.
- Initial AI regression: 141/142 passed. An authentication fixture assumed a mini tote always fits; it now selects an available recommendation. Focused follow-up passed 27 tests in 51.440 seconds. Final acceptance regression: **144 tests passed in 180.564 seconds**, including explicit area-cache invalidation and hole-aware fitting. The subsequent final measurement/recommendation/blueprint check passed **43 tests in 86.659 seconds**, covering measurement-basis propagation.

Logs and actual inference JSON are saved in ignored `docs/runtime/`. No user credentials, private projects, weights or virtual environments are committed.

## Errors and limitations

The initial synthetic perspective test returned 20.532 cm for a 20 cm span, outside its 0.5 cm tolerance. OpenCV subpixel corner refinement resolved it without widening tolerances; all 11 original calibration tests then passed. Authenticated photo loading initially failed because a URL object bypassed the existing fetch cookie wrapper; passing its string URL fixed it. Native screenshot capture initially returned the wrong foreground window, but in-app browser access recovered and visual verification proceeded. A marker download event timed out despite an HTTP 200 attachment response; the UI now downloads an authenticated blob to avoid navigation, and the final browser download succeeded. The downloaded bytes match the generated A4 artwork.

No tape-measured real garment photographs were supplied. No physical accuracy result is claimed. A single marker assumes a flat common plane and verified print size; lens distortion, folds, shadows, segmentation errors and occlusion introduce error. Geometric fallback and region boundaries are approximate image anchors, not tailoring seams; the shirt example had an incorrect sleeve fallback that needs human correction. Quick values are standard-size estimates, and Manual scaling does not verify garment shape. Do not cut fabric based solely on these predictions.

## Changed files

- Model package/worker: `config/model02/*`, `scripts/setup_model02.py`, `scripts/model02_worker.py`, `app/services/model02_client.py`; shared transport updated in `model01_client.py`.
- Geometry/calibration/persistence/API: `app/services/landmarks.py`, `calibration.py`, `measurements.py`, `measurement_store.py`, `app/routers/measurements.py`, and scoped gating/invalidation changes in `app/main.py`, `garments.py`, `segmentation_store.py`.
- Visible-only downstream adaptation: `app/services/panel_geometry.py`, `recommendations.py`, `product_blueprint.py` and the panel generation path.
- Review interface: `web/measurement-review.js`, `web/index.html`, `web/app.js`, `web/segmentation-review.js`, `web/segmentation-review.css`.
- Tests and context: `test/test_measurements.py`, relevant existing fixture/gate tests, `AGENTS.md`, `PROGRESS.md`, and Sprint 2 documentation.

Setup, API contracts and measurement limitations are detailed in `MODEL02_MEASUREMENTS.md`. Review acceptance before merging into any stable application. Stop before Sprint 3.

## Synthetic calibration results

| Rendered scene | Known span (cm) | Estimated span (cm) | Known visible area (cm²) | Estimated area (cm²) |
|---|---|---|---|---|
| Frontoparallel | 15 × 20 | 15.017 × 20.023 | 300 | 300.694 |
| Perspective warp | 15 × 20 | 15.128 × 20.136 | 300 | 303.750 |

These are rendered test scenes, not camera or tape measurements. Exact test transforms and tolerances are in `test/test_measurements.py`. Actual values are saved in `docs/runtime/sprint2-synthetic-evidence.json`; scene images and corrected real-photo landmarks are in `artifacts/sprint2/` locally. `scripts/verify_model02.py` reruns actual inference and saves a visual smoke report without making accuracy claims.

## Acceptance and preservation

The browser downloaded `Downloads/ecostitch-5cm-marker (1).svg`. Saved Quick corrections reloaded after the final server restart and retained the edited landmark separately from original predictions. The live visible-region panel endpoint returned HTTP 200 with equal measurement/panel area. Both app environments pass `pip check`. Original source is clean at `fba4479`, its environment is unchanged, and APIs/web apps on 8000/8080 and 8001/8081 returned HTTP 200. Existing template geometry remains available for Quick estimates and legacy direct unit tests; the AI saved-project source path uses observed regions instead of assuming unseen pieces.

No unresolved software acceptance blocker remains. Real garment tape comparison was unavailable and remains a physical-validation limitation. Review representative flat garments before practical use; fallback points can be visibly wrong and require correction. Model inference and synthetic checks are not evidence of tailoring-grade measurement accuracy.

Git reference: branch `ai-v1/sprint-2`; completion tag `ai-v1-sprint2-complete` (publication verified at completion).

Final cache/provenance audit: area summaries are explicitly cleared with segmentation and measurement changes. Recommendations and product blueprints retain the confirmed measurement basis; they no longer label calibrated/manual sources as database-size measurements. Focused downstream verification covers these related changes.
