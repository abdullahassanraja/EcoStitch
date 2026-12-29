# EcoStitch AI V1 upcycling workflow

The workflow now has nine stages with a saved-project timeline. The compact review screens retain category and mask edits, measurement modes, damage review, fabric confirmation and panel correction. Products use the existing suitability and fit checks. Selecting a product opens a separate preview using fabric from validated placements. Finish keeps the cutting PDF, stitching guide and explicit Green Meter completion.

## Implementation

- `web/index.html`, `web/app.js`, `web/upcycling.js` and `web/upcycling.css` contain the workflow layout, navigation, loading feedback and saved-state recovery.
- `web/*-review.js`, `web/pattern-view.js`, `web/impact.js` and `web/recommendations.css` present the existing review and geometry services. Reference photographs live under `web/assets/upcycling/`, with credits in the catalogue.
- Setting `window.ECOSTITCH_LEGACY_CUTTING_VIEW = true` before `panel-review.js` loads restores the original tab. The default uses a review dialog and retains the same confirmation and editing controls.
- Model inference requests and preview generation show a spinner, their current task and rotating tips. Errors still surface through each stage’s existing status. No progress percentages are inferred from elapsed time.

## Browser evidence

[Before upload](screenshots/upcycling-ux/before-upload-1366.png) · [After upload](screenshots/upcycling-ux/01-upload-1366-light.png)
[Before garment review](screenshots/upcycling-ux/before-garment-1366.png) · [After garment review](screenshots/upcycling-ux/02-garment-1366-light.png)

[Measurements](screenshots/upcycling-ux/03-measurements-1366-dark.png) · [Damage](screenshots/upcycling-ux/04-damage-1366-dark.png) · [Fabric](screenshots/upcycling-ux/05-fabric-1366-dark.png) · [Panels](screenshots/upcycling-ux/06-panels-1366-dark.png) · [Products](screenshots/upcycling-ux/07-products-1366-dark.png) · [Preview](screenshots/upcycling-ux/08-preview-1366-dark.png) · [Finish](screenshots/upcycling-ux/09-finish-1366-dark.png)

[Upload feedback](screenshots/upcycling-ux/inference-upload-1366.png) · [Landmark inference feedback](screenshots/upcycling-ux/inference-measurements-1366.png)

[Viewport checks](screenshots/upcycling-ux/viewport-checks.json) include 54 stage captures at 1366 × 768, 1920 × 1080 and 390 × 844 in both themes. No horizontal overflow or browser script errors were recorded. Edge ran against an isolated local database with synthetic garment photos and controlled predictions. All five garment categories reached product recommendations. A short-sleeve top also reached explicit completion through an automatically generated preview, backward navigation and saved-project recovery. The workflow used real APIs for persistence, fixture-fabric extraction, preview rendering and completion. Git checkpoint `b2ce87a3317dc994cf3156e90ceff48eeb8e12` supplied the before views.

## Regression results and limitations

- JavaScript UI regression suite: 24 passed. AI V1 backend: 263 passed. Original V0 backend: 95 passed.
- The focused cutting API suite passed all five tests. Reruns used a short Windows temporary path after the first run hit the path-length limit.
- Tote, pouch, cushion, coaster, bookmark and scarf families have licensed reference photos. Placemat, table runner and patchwork patch cards currently use text. Wikimedia Commons DNS was unavailable from this environment.
- Expanded controls and the legacy import notice can add vertical scrolling. Quick measurements remain estimates. Pattern and assembled views are illustrative. Visual tests used synthetic input and did not assess live model accuracy or physical sewing fit.

Checkpoint: `refs/checkpoints/before-upcycling-ux` at `b2ce87a3317dc994cf3156e90ceceff48eeb8e12`.
