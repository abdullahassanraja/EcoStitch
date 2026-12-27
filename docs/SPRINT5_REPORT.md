# Sprint 5 — recommendation review and target panel library

Status: software checks complete; user confirmed the updated product flow works. Separate mobile acceptance/screenshots remain unverified. This snapshot precedes the newly requested source-overlay and clothing-product extension.

## What previously existed

The repository already had `recommendations.py`, recommendation/selection routes in `local_data.py`, product blueprints and PDF export, and the web screen in `impact.js`. There was no Sprint 5 report. Recommendations were gated correctly by upstream confirmations, but the main panel action became disabled after saving and the remaining entry was a secondary button. The confirmation event also regenerated/reloaded source panels unnecessarily. This made the next step difficult to discover. Recommendations previously used seven prototype catalogue entries and garment-category assumptions rather than the confirmed fabric appearance.

## Changes

- Explicit Cutting View confirmation now continues to recommendations. Reopening a confirmed project shows **View product recommendations →** on the primary action. Unreviewed Pattern View still sends the user to actual Cutting View; it cannot confirm illustrations.
- The confirmation event updates client source data without regenerating panels. Recommendations continue to use confirmed visible regions, damage/clearance exclusions, disconnected components and holes. Illustrative front/back templates are rejected as stock.
- `config/product_panels.json` is the reusable product library. It records family, size, rectangular shapes, descriptive labels, finished/cut dimensions, quantity, seam allowance on each edge, fabric requirements and required extras. Existing catalogue rows are updated by version; retired database entries cannot reappear in recommendations. No database rows were deleted.
- Confirmed fabric appearance participates in suitability filtering. Unknown material is explicitly conditional on a physical check. Appearance does not establish weave, strength, stretch, grain or fiber composition. Tote templates require a stable, strong fabric; silk, viscose and wool appearances are excluded for these simple unreinforced tote templates.
- Selection checks source fingerprint and upstream review revisions before saving. Existing invalidation of selected products after source/fabric changes remains.
- The selected product shows clean white target patterns, with one common physical display scale, IDs, quantities, cut/finished dimensions and allowance guides. Target panels are separate from source panels. No source placement map or mapped-layout export is displayed in Sprint 5. Legacy endpoints are preserved; no new Sprint 6 layout or stitching module was implemented.

## Product sizes

All cut dimensions below include 1 cm allowance on every edge. Dimensions are prototype specifications, not independently sewn/fit-validated patterns.

| Family / size | Required cut panels (cm) | Extras |
| --- | --- | --- |
| Tote / Pocket | Body 14 × 18, cut 2; handle 4 × 22, cut 2 | None |
| Tote / Mini | Body 22 × 26, cut 2; handle 6 × 30, cut 2 | None |
| Tote / Regular | Body 30 × 34, cut 2; handle 6 × 46, cut 2 | None |
| Pouch / Small | Body 12 × 10, cut 2 | 10 cm zipper |
| Pouch / Regular | Body 22 × 16, cut 2 | 20 cm zipper |
| Cushion cover / 36 cm | Front 38 × 38, cut 1; back 38 × 26, cut 2 | Cushion insert |

Small variants were added after the user's real trouser example: about 2,675 cm² total area did not guarantee 22 cm-wide pouch pieces inside 18–19 cm-wide legs. The smaller templates undergo the same containment, non-overlap, damage and reserve checks. The fit rules were not relaxed.

## Verification

| Check | Actual result |
| --- | --- |
| Final library/material/damage/narrow-stock tests | 7 passed / 1.583 s |
| Product selection / blueprint / persistence | 8 passed / 48.366 s before small-size expansion |
| Authentication and ownership with expanded library | 13 passed / 16.885 s |
| Target rendering, source aspect ratios, fixed inspector | 8 Node tests passed / 504.998 ms |
| Original application regression | 95 passed / 111.989 s; original source unchanged |
| Final complete AI suite | 215 passed / 485.997 s |
| Stored real-trouser geometry with small sizes | Pocket tote and small pouch fit; larger tote/cushion rejected for area, mini tote/regular pouch for geometry. This is a service check, not final browser acceptance. |
| Live repository-shirt test-account API | Regular pouch, pocket tote and small pouch returned; small-pouch selection/blueprint persisted; source geometry and all review IDs unchanged |
| Native Edge desktop | Confirmed actual trousers reached recommendations automatically; exclusion reasons expanded and inspected before smaller variants were added |
| Final desktop positive selection | User manually confirmed “yes it is working” |
| Mobile/narrow positive selection | Not separately confirmed |

The first full run was stopped after the user requested smaller variants. It also exposed an authentication fixture assuming the original catalogue always produced a candidate. The expanded library passes that authentication suite without weakening its assertions. Interrupted/superseded runs are not acceptance results.

Live API evidence: [live-api.json](evidence/sprint5/live-api.json). Real-trouser service evidence: [real-trousers-small-sizes.json](evidence/sprint5/real-trousers-small-sizes.json). This is API evidence, not browser evidence. Detailed private logs remain ignored in `docs/runtime/sprint5-*`.

## Screenshot evidence

This desktop capture shows the initial real-trouser no-fit case and its expanded reasons **before** the small pouch and pocket tote were added. It is historical evidence of honest exclusions, not the final small-product result.

![Initial real-trouser exclusions](evidence/sprint5/desktop-no-fit.png)

The user confirmed the updated product flow works. Fresh positive-selection and mobile screenshots remain unavailable. The browser tool cannot access the Codex in-app browser and reported both native Edge windows minimized; the user chose to verify the updated flow manually. No screenshot or mobile acceptance is fabricated.

## Limitations

The bounded greedy rectangle search can miss a feasible arrangement; a negative result is not a mathematical impossibility proof. Quick dimensions remain approximate. ArUco measurements assume coplanar flat fabric; manual dimensions retain their supplied scale. Only visible confirmed material is counted. Seams, pockets, folds and grain can make physically usable fabric smaller than the reviewed mask. The percentage reserve is an area budget, not a guaranteed uniform boundary margin. No tape accuracy, fabric strength, sewn-product fit or production pattern grading has been measured in this sprint. Physical checks remain necessary.

## Files and Git

Sprint 5 changes: `config/product_panels.json`, `app/services/recommendations.py`, `app/routers/local_data.py`, `web/panel-review.js`, `web/app.js`, `web/impact.js`, `web/index.html`, `web/recommendations.css`, `test/test_sprint5.py`, `test/test_product_blueprint.py`, `test/product_recommendations_ui.test.cjs`, this report and `PROGRESS.md`.

The review commit also saves the previously authorized, uncommitted hybrid and plain-pattern work required by this pipeline. Its separate reports describe that scope. No weights, credentials, uploads, database or runtime logs are included. Original sibling source is untouched.

Git review reference: `ai-v1-sprint5-review` on `ai-v1/hybrid-panels` (review snapshot, with mobile visual acceptance outstanding). Software review publication does not mean unverified browser acceptance is complete.

FYP evidence: reusable structured product knowledge; integration of confirmed AI outputs with deterministic geometry; human confirmation gates; source/target data separation; honest negative cases; ownership/invalidation/regression testing. No new model-training performance is claimed.
