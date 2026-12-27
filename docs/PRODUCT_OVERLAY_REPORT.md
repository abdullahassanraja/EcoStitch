# Product panels / source-placement preview

Status: implementation and automated verification complete; review published with visual acceptance outstanding. Fresh browser visual acceptance remains manual/unverified. This is the user's explicit follow-up after confirming Sprint 5 works; no unrelated stitching or model-training module was started.

## Delivered

The selected product has two equal desktop columns, stacking below 800 px:

1. **Product panels:** plain white sewing-pattern masters, IDs, quantities, dimensions and seam references. Pieces share one physical display scale within this view.
2. **Where they come from:** blue confirmed source regions with green numbered target pieces, white damage holes/exclusions and readable source-to-target assignments. Coordinates come from the existing fit result; no illustrative source front/back piece is counted as stock. Each source region shares one display scale. The two views have independent display scales, explicitly disclosed.

The source preview follows the supplied V0-style schematic reference. Blue outlines are actual confirmed usable geometry, not invented rectangular fabric or an inferred hidden back. Rotation and mirrored target pairs are transformed with their placement rectangles. This is a geometric preview, not physically validated cutting instructions. No actual source image or mask is modified, and no new mapped PDF or stitching guide is offered.

## Additional catalogue entries

The existing tote/pouch/cushion variants remain. The library now includes **Simple shorts (small prototype)**, **Child's shirt (small child prototype)** and **Simple vest (child prototype)**. These are not age-graded or independently sewn/fit-validated patterns. Their visible badge and fabric notes say prototype / geometry fit only. A suitable neck opening, seam matching, finishing, wearer measurements and construction need review.

| Clothing prototype | Cut dimensions (cm), including approximate 1 cm allowance |
| --- | --- |
| Shorts | Front leg 24×32, cut 2 mirrored; back leg 26×34, cut 2 mirrored; waistband 58×7, cut 1 |
| Child shirt | Front 26×32, cut 1; back 26×32, cut 1; sleeve 20×14, cut 2 mirrored |
| Child vest | Front 14×28, cut 2 mirrored; back 26×28, cut 1 |
The prototypes reuse existing V0-style body, neckline, sleeve and leg outlines, with a separate vest-front outline. The reproducible generator is `scripts/build_clothing_templates.py`; its output is stored in `config/product_panels.json`. A 1 cm outward allowance uses existing OpenCV raster geometry at 0.05 cm resolution; contours are simplified with a 0.1 cm tolerance. This is an approximate prototype allowance, not exact production drafting.

Packing remains conservative: it fits non-overlapping **cut bounding rectangles** inside actual source geometry, excludes holes and respects reserve. This safely encloses the target cut shapes but can reject a valid tighter polygon arrangement. The library records shape outlines, seam lines, mirror pairs, sizes, quantities, fabric requirements and extras. Unknown fabric remains conditional on physical checking. New garment products are separate from supported source-model classes; no model class or weights changed.

Legacy rectangle PDF APIs remain intact. Shaped clothing prototypes return an explicit 409 rather than emitting incorrect rectangular garment masters; the UI does not offer those exports.

## Actual tests/evidence

| Check | Result |
| --- | --- |
| Prototype allowance / mirror / rotation tests | 3 passed / 0.136 s |
| Expanded library/material/narrow-stock tests | 7 passed / 0.807 s |
| Blueprint, selection, persistence and safe PDF handling | 8 passed / 94.776 s |
| Actual JS target/overlay render commands and existing interactions | 9 passed / 376.061 ms |
| Final full AI regression | 218 passed / 770.295 s |
| Original app | Prior 95 tests passed / 111.989 s; source remains isolated and unchanged |
| Live repository-shirt API | Pocket-tote target/placement IDs and outlines returned; selection persisted; source geometry and all upstream review IDs unchanged |
| New desktop/mobile browser screenshots | Not executed; user chose manual browser verification |

The initial overlay test used a target too small for an in-canvas label; labels intentionally remain in the readable assignment list for thin pieces. The fixture was corrected to exercise both an in-canvas label and the assignment list. Final rerun passed. No functional fit rule was relaxed.

Live evidence: [live-api.json](evidence/product-overlay/live-api.json). These generated outline exports are **not browser screenshots**:

![Shorts outline export](evidence/product-overlay/simple_shorts-renderer.png)
![Child-shirt outline export](evidence/product-overlay/child_shirt-renderer.png)
![Vest outline export](evidence/product-overlay/simple_vest-renderer.png)

## Files / review reference

Changes: recommendation placement metadata; shape-aware blueprints and safe export guard; structured clothing prototypes and generator; `web/impact.js`, `web/index.html`, `web/recommendations.css`; geometry/UI tests; progress, scope and this report. No dependencies, weights or original application source changed.

Base Sprint 5 review: `d231cfb`, tag `ai-v1-sprint5-review`, already pushed. Extension review reference: `ai-v1-product-overlay-review` on `ai-v1/hybrid-panels`, published review. A review tag does not assert physical sewing fit or unexecuted mobile acceptance.
