# Hybrid garment panels — implementation and acceptance

Scope: approved panel-generation fix only, on `ai-v1/hybrid-panels`. No retraining, new dependency, paid service, dashboard change or subsequent sprint.

## Behavior

Before: axis-aligned region cuts, V1/V2/V3 emphasis, artificial fabric fill, independently stretched diagram boxes and the largest external polygon only.

After: five class-specific templates use reviewed body/shoulder/crotch anchors, silhouette concavities and geometric fallbacks. Cuts are intersected with the confirmed segmentation and saved damage/clearance usable mask. Stable V IDs remain internal; descriptive Body, Sleeve A/B, Upper Section, Leg A/B, Bodice and Skirt labels are editable. A/B do not assert anatomical orientation. Dress waist divisions are suggestions.

Each original-image usable pixel belongs to exactly one part. Corrections reassign pixels with a brush; the server rejects overlaps, gaps, invalid IDs and pixels outside usable fabric. Confirming recalculates dimensions/areas/textures and clears product selections and cached previews. Immutable proposals and confirmations retain upstream segmentation/measurement/damage revision IDs. Changing fabric does not regenerate these parts. Recommendations and PDF export require explicit panel confirmation.

All disconnected components and holes are retained. Packing treats disconnected remnants as separate stock and uses unsimplified boundaries; no cut spans their gaps. Tiny degenerate remnants remain in the raster/area but cannot supply polygon cutting stock. Convex hulls are used only to find rendering extents, never to fill cutting geometry.

Textures come from the original photograph with transparent excluded pixels. The existing measurement homography rectifies them into one body-aligned physical plane with nearest-neighbor sampling. All panels share display scale. Dimensions are width/length extents in that plane, not verified seam lengths. Provenance remains estimated, calibrated planar estimate or manually supplied scale.

The desktop interface uses approximately 80% preview / 20% controls, a bounded image window and fixed-in-sidebar confirmation/export actions. Secondary controls scroll within their sidebar. On phones, the complete preview sits above controls in one column; controls remain reachable by normal vertical scrolling. Black controls use white text; confirmation is green.

## Evidence

Repository `shirt.webp` was tested through its existing confirmed Model 01/02B/damage/fabric workflow. A browser sleeve-boundary brush correction changed Sleeve A usable area from 154.63 to 165.20 cm². The corresponding Body area decreased; rounded part totals remain 1925.99 cm² versus the 1926.00 cm² saved Quick estimate. This is a consistency check, not physical accuracy validation. Upstream predictions were reused.

Desktop checks used 1280×720: full canvas and confirmation/recommendation/PDF actions fit in the viewport. Phone checks used 390×844: the 350 px preview and controls stack without horizontal overflow. Confirmation and downstream actions are reachable. Saved correction survived frontend reload; final API restart verification is recorded in PROGRESS.md.

Before:

![Before](evidence/hybrid-panels/before.jpg)

After:

![After desktop](evidence/hybrid-panels/after-desktop.jpg)

Phone:

![Phone preview](evidence/hybrid-panels/after-mobile.jpg)
![Phone actions](evidence/hybrid-panels/after-mobile-controls.jpg)

Synthetic class checks:

![Five synthetic class checks](evidence/hybrid-panels/synthetic-classes.png)

## Validation

- Final focused hybrid run: 16 passed / 112.873 s. Tests cover all five templates, reviewed-anchor rotation, unreliable/missing anchors, damage exclusion, exact non-overlap and coverage, known dimensions/areas, exact source texture pixels, perspective correction, holes/components, conservative packing, review gates, immutable history, stale saves, ownership, correction recalculation and cache safety.
- Saved sleeveless-dress API, all-three-parent invalidation and hanging long-sleeve recognition are included in the final focused suite. Five additional distinct synthetic shapes also preserved exact union with zero overlap.
- Original application: 95 passed / 140.110 s; original worktree clean at `fba4479`.
- Earlier complete hybrid AI regression: 192 passed / 611.287 s; the final revision-safety focused run passed 17 / 103.747 s. Current Pattern View regression is recorded in PATTERN_VIEW_REPORT.md. JavaScript syntax checks passed.
- Initial targeted run found and fixed a pixel-cell extent rounding error; a test URL was corrected. Initial full regression (188 tests) found two failed assertions and one fixture error: a skipped panel review gate, fixture-generated geometry in a missing-source test and a trousers-label assertion. Fixtures were corrected without weakening the new confirmation requirement. Superseded partial reruns are not counted as acceptance. A hanging-sleeve stress check also identified an overly broad body-width estimate; shoulder-based width fixed it and the new regression passes.

Local detailed logs and synthetic review data: ignored `docs/runtime/hybrid-*`. Weights, credentials, database and private uploads are excluded from Git. Tracked screenshots use only the existing repository garment and synthetic reviewer account.

## Changed files

- `app/services/hybrid_panels.py`: template partitioning, exact mask validation, retained contours, dimensions and source textures.
- `app/services/panel_store.py`, `app/routers/panels.py`: revision-bound proposals, corrections and owner-scoped API.
- `app/services/recommendations.py`: independent cutting stock per disconnected component.
- `app/routers/garments.py`, `app/main.py`: hybrid generation and downstream confirmation gate.
- `web/panel-review.js`, `web/panel-review.css`, `web/index.html`, `web/app.js`: texture preview, readable metrics, editor and responsive sidebar.
- `test/test_hybrid_panels.py`: dedicated geometry/API acceptance tests.
- `test/auth_test_support.py`, `test/test_fabric.py`, `test/test_impact_recommendations.py`, `test/test_measurements.py`: existing fixtures and assertions adapted to explicit panel review and meaningful labels.
- `AGENTS.md`, `PROGRESS.md`, this report and `docs/evidence/hybrid-panels/`: scope, actual outcomes and visual evidence.

## Limits and FYP evidence

Visible fabric only; no duplicated front/back layers. Quick dimensions remain standard-size estimates; manual dimensions provide scale rather than verified regional boundaries. ArUco results assume a flat shared plane and correct print size, with lens/printing/fold error unverified. No tape-measured photos were supplied. Real-photo acceptance covers one shirt; the other categories and perspective truth were tested synthetically. Templates cannot infer sewing seams, hidden layers, fabric grain or drape, and need human inspection before cutting. The conservative rectangle packer can miss feasible arrangements. Damage exclusions inherit the user's confirmed inspection and clearance; they do not guarantee defect-free cloth.

FYP evidence: model-output reuse and hybrid geometry; human correction with immutable provenance; measurable geometry invariants and synthetic calibration truth; access control and stale-revision tests; real garment and responsive UI evidence; original-system regression and explicit limitations.

Superseded by PATTERN_VIEW_REPORT.md. No hybrid completion tag was created; current Pattern View visual acceptance remains pending browser access.
