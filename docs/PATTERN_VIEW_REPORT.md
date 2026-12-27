# Professional Pattern View and Cutting View

Status: compact desktop Pattern/Cutting Views and fixed inspector checked on the saved sleeveless dress in native Edge; all-five/mobile visual acceptance remains pending. No unrelated sprint or model retraining was performed. The original sibling application is preserved.

## Delivered behavior

Pattern View defaults to clean, fabric-textured sewing-pattern illustrations on white. V0 size templates and legacy leg/skirt geometry are reused; parametric neckline, armhole, sleeve-cap and bodice shapes extend the five supported categories.

| Category | Illustrative IDs and pieces |
| --- | --- |
| Short-sleeve top | A1/A2 Body front/back; B1/B2 Sleeves A/B |
| Long-sleeve top | A1/A2 Body front/back; B1/B2 long Sleeves A/B |
| Trousers | A1/A2 front legs; B1/B2 back legs; C1 Waistband |
| Sleeved dress | A1/A2 Bodice front/back; B1/B2 Skirt front/back; C1/C2 Sleeves |
| Sleeveless dress | A1/A2 Bodice front/back; B1/B2 Skirt front/back |

A/B are neutral identifiers and do not assert anatomical orientation. Pieces share one metric scale and non-overlapping presentation slots. Confirmed Sprint 2 dimensions are used where available. Other dimensions retain explicit V0 size or proportional-template provenance. Unreliable cuff landmarks use the size fallback. Front/back illustrations are displayed separately; unseen back design is unverified and adds no cutting stock. Quick squat dress proportions use disclosed V0 aspect-ratio fallbacks without modifying confirmed cutting measurements. Fit entire sheet and zoom controls change presentation scale only.

Hover, tap or focus a piece to inspect its ID, name, width, length, illustrative area and measurement sources. Arrow keys move between pieces; Escape exits piece focus. Details remain in the fixed side inspector; native and cursor-following tooltips are removed. Readable piece buttons provide the same inspector. Centimeter/inch conversion affects displayed lengths; areas stay in cm². The existing equal 50/50 layout and stacked phone layout remain.

Texture sampling uses a rectangle entirely inside the confirmed usable mask, after damage and clearance. A representative patch with less broad illumination variation is selected; its pixels are copied unchanged. Repetition is uniform rather than stretching the photograph into a pattern. If there is no safe patch, white templates and an explicit warning replace the texture. No external image generator or paid service is used.

Cutting View retains the original confirmed usable geometry, holes, disconnected remnants, damage exclusions and boundary/label editor. It alone supplies available material and recommendation/packing geometry. The Pattern View API writes only owner-scoped presentation assets, leaving stock, corrections and recommendations unchanged. The stock engine explicitly rejects pieces flagged as illustrative. Pattern View sends an unconfirmed user to Cutting View rather than confirming an illustration.

The existing size-template PDF remains available and is labeled **Size-template PDF**. It remains a schematic estimate; it is not a verified full-scale cutting layout. Product feasibility continues to use actual confirmed cutting stock.

## Verification

| Check | Actual result |
| --- | --- |
| Focused Python geometry, texture and API tests | 15 passed / 19.371 s |
| Node DOM-event interaction tests | 5 passed; no failures/skips |
| Complete AI regression before front/back refinement | 206 passed / 628.356 s; latest focused refinement tests passed |
| Original application regression | 95 passed / 110.891 s |
| Real saved repository shirt API | Pattern render available; cutting fingerprint, recommendations and confirmation identical before/after |
| Browser check | Native Edge: saved sleeveless dress Pattern/Cutting tabs and fixed inspector verified; all-five/mobile screenshots pending |

The focused tests cover every category, fallback sizing, partial/invalid dimensions, outline extents/areas, unchanged source-pixel colors, background/damage exclusion, clipping, empty-texture behavior, stock misuse rejection, owner-only access and stale upstream reviews. DOM-event tests verify the actual inspector script through simulated events, not an actual browser layout.

The original source worktree remains clean at `fba4479`. No dependencies, weights or original-application source were changed. No physical measurement accuracy, pattern grading or sewing-fit result is claimed.

Run checks from the AI worktree:

```powershell
.venv/Scripts/python.exe -m unittest discover -s test -v
node --test test/pattern_view_ui.test.cjs
node --check web/pattern-view.js
node --check web/panel-review.js
```

Detailed private/runtime logs: ignored `docs/runtime/pattern-view-*`. Superseded partial runs are not included in acceptance totals.

## Before and after evidence

Before: the earlier browser capture of irregular photograph regions. This is historical evidence, not a fresh screenshot of the new interface.

![Earlier photograph-region view](evidence/hybrid-panels/after-desktop.jpg)

After: actual repository-shirt **renderer export**, not a browser screenshot. This example uses Quick size estimates and has one sleeve-length fallback.

![Real-shirt pattern renderer export](evidence/pattern-view/real-shirt-render.png)

All five categories below are **renderer exports using synthetic textile pixels**, not photographs of five real garments or browser screenshots. Their standard-size provenance is recorded in [render-manifest.json](evidence/pattern-view/render-manifest.json).

![Short-sleeve top export](evidence/pattern-view/short_sleeve_top-render.png)
![Long-sleeve top export](evidence/pattern-view/long_sleeve_top-render.png)
![Trousers export](evidence/pattern-view/trousers-render.png)
![Sleeved dress export](evidence/pattern-view/sleeved_dress-render.png)
![Sleeveless dress export](evidence/pattern-view/sleeveless_dress-render.png)

## Limitations and remaining acceptance

These follow conventional pattern presentation, but are not production-ready, graded sewing patterns. Seam allowance, actual grain, seam positions, motif placement, stretch and drape are not verified. Repeated photo swatches can retain shading or visible tile boundaries. Large prints/logos outside the selected swatch are not reconstructed. Sampling trusts the user's confirmed mask. Quick and manual scaling limitations from Sprint 2 remain; ArUco scaling assumes a shared flat plane. No tape-measured garment photos were supplied.

Fresh desktop/mobile screenshots and visual inspection for all five classes remain required once browser access is restored. Do not mark this work 100% accepted before those checks pass. The UI event tests and renderer exports do not substitute for them.

## Change inventory and Git

New presentation code: `app/services/pattern_view.py`, `web/pattern-view.js`, `test/test_pattern_view.py`, `test/pattern_view_ui.test.cjs`, and renderer evidence. Existing panel API/store, recommendation stock guard, panel HTML/CSS/editor and progress/scope documents connect the views.

This review commit also includes the previously uncommitted hybrid cutting foundation needed by Cutting View: `app/services/hybrid_panels.py`, `app/routers/panels.py`, `app/services/panel_store.py`, its source-generation/confirmation gates in `app/main.py` and `app/routers/garments.py`, component-aware packing, and the adapted regression fixtures. No fabric-screen fix or unrelated module was added.

Review reference: branch `ai-v1/hybrid-panels`, review tag `ai-v1-pattern-view-review`. The tag denotes the published review implementation, not completed visual acceptance.

Latest presentation refinement: closer template rows and pairs, 480 px fitted pattern display, aspect-fitted Cutting View canvas without empty lower space or duplicate tiny labels. Export backing canvas retains measurement labels. Cutting geometry and availability remain unchanged.

## Latest user override: plain Pattern View
The user requested simple panels without uploaded fabric texture. This supersedes the textured Pattern View description above: browser templates and generated pattern exports now use white fills and dark outlines. Labels, dimensions, front/back distinctions and the fixed inspector remain. Pattern View no longer fetches texture images. Cutting View continues to use the actual photograph and confirmed usable geometry.
