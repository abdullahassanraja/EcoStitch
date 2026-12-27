# Sprint 6 — cutting layouts and actual-fabric product previews

Status: implemented and verified; full suites, final focused checks and desktop/mobile browser checks passed. Publication is recorded in PROGRESS.md. Stop before stitching-guide integration. No physical sewing validation is claimed.

## Catalogue: activated versus planned

The reusable knowledge base retains all **40 requested families**, plus the earlier child-shirt prototype: **43 size entries, 12 active / 31 planned**. The 12 active size entries cover **10 simple product families**:

| Active family | Supported size(s) |
| --- | --- |
| Tote | Regular, Pocket |
| Mini tote | Mini |
| Zipper pouch | Regular, Small |
| Cushion cover | 36 cm |
| Placemat | Regular |
| Coaster | Square |
| Table runner | Short |
| Scarf | Short woven |
| Bookmark | Regular |
| Patchwork patch | Square |

All other requested products stay planned, including fitted clothing, stretch-dependent garments and protective oven mitts. Their metadata records panel drafts, quantities, intended sizing, materials/stretch, allowances or explicit pending values, supplies and difficulty. No unfinished dimensions or physical validation results are invented. [Catalogue report](CATALOGUE_EXPANSION_REPORT.md) lists every planned family.

An active entry must have complete geometry, material requirements and a complete original mockup scene mapping every required panel instance. Missing mappings exclude it from recommendations. Existing stable-fabric checks remain; appearance cannot establish stretch, strength or composition. Clothing needs fit/construction validation. Oven mitts need suitable certified insulation and safety testing and are not recommended.

## Working flow

1. Confirm segmentation, measurements, damage, fabric and actual source regions; choose a feasible product.
2. Generate a cutting preview from the existing Sprint 5 placements. The API rechecks source containment, damage/clearance holes, quantities, non-overlap and permitted rotation.
3. The original photograph shows labelled target boundaries. Each component's centimetre coordinates are mapped through the inverse confirmed measurement homography into photograph coordinates.
4. Extract the actual fabric at those coordinates. Every sampled pixel must belong to the confirmed usable mask and source part. A failing extraction is rejected; background is never replaced by stock fabric or filled in.
5. Show individual extracted panels on white, with consistent scale, IDs and dimensions. Render an illustrative product from those patches using the shared OpenCV engine.
6. Regenerate using the alternate pack order, or select a panel/source region and edit X/Y/90° rotation. Invalid changes preserve the last saved layout; successful changes require a new confirmation.
7. Explicitly confirm the cutting review to enable PDF download. No completion event or stitching guide is generated automatically.

No hidden back layer, illustrative source template or extra material is counted. Region component IDs map separate remnants independently. Existing conservative bounding-box packing encloses the rectangular target panels; percentage reserve remains an area budget, while the confirmed damage mask supplies the physical clearance exclusions.

## One reusable mockup engine

`product_mockup.py` interprets original scenes in `config/product_mockups.json`. `scripts/build_mockup_templates.py` reproducibly creates the 12 scenes and updates the catalogue's mockup-readiness references. Each scene contains a white canvas, original component silhouettes/masks, perspective quads, UV coordinates, source-panel instance IDs, shadows, subtle lighting/fold modulation and stitch/seam details. Handles use adjacent UV segments of their actual extracted handle patches. Front/back materials remain separate required instances even where the back is partly occluded in the illustrative scene.

The engine uses `getPerspectiveTransform` / `warpPerspective` and clips every component to its mask. Soft shadows and neutral stitching are drawn locally. Texture is taken only from verified extractions; no external imagery, generic denim, commercial API or image generation is used. Blank scenes and component masks are saved with each generated preview.

These are illustrative 2.5D composites. Finished drape, seam matching, print scale, cloth grain and sewn appearance are not verified. Low-resolution input remains low-resolution; collars, labels, seams or buttons within a confirmed cut remain visible and require physical review. Subtle lighting affects brightness; raw extracted patches retain original source colors exactly. Renderer exports do not establish photorealism or sewing fitness.

## Persistence, ownership and invalidation

Owned immutable `cutting_previews` records save the verified layout, photo quads, raw patch URLs, extracted sheet, blank scene, component masks, product mockup, measurement mode/basis/calibration and panel-to-component mappings. Original preview lineage and user-adjusted/regenerated provenance are retained. User confirmation is a separate project field.

Signatures include all five upstream confirmation IDs, selected product, actual source-panel fingerprint, source image reference, product specification, scene specification and preview version. Source, damage, fabric, measurement, region or selection corrections invalidate the preview and confirmation automatically. Stale writes are rejected inside a transaction. Assets and endpoints enforce project ownership. Old immutable records remain history; stale previews cannot be reopened or exported as current.

## PDF behavior

A4 and Letter reuse the existing PDF engine. The reviewed export includes a cutting list, dimensions/quantities, allowance and assembly references, original photograph with boundaries, source-region placements, measurement provenance and a 5 cm printer check.

**Quick and manual modes export estimated review pages only, without physically scaled masters.** Full-size master tiles are available through the new flow only for confirmed ArUco planar calibration. Even calibrated exports require the print check and physical fabric verification; no measured accuracy is claimed. Legacy rectangle-export APIs are preserved. Assembly references identify panel relationships; no stitching-guide integration was added.

## Actual tests and browser checks

| Check | Actual result |
| --- | --- |
| Complete AI V1 suite | 235 passed / 911.670 s |
| Complete original-application suite | 95 passed / 140.955 s; sibling source clean |
| Final focused cutting/API/perspective/PDF refinements | 12 passed / 62.610 s |
| Final stale-export race guard | 1 passed / 11.265 s |
| Final UI state/render/overlay/aspect-ratio tests | 12 passed / 435.394 ms |
| All 12 active sizes | Complete quantities, feasible fixture layouts, exact source-pixel colors, no fixture background contamination, required component mappings and successful blank/mockup rendering |
| Damage/clearance, overlap, missing/duplicate targets, disallowed rotation | Explicitly rejected |
| Perspective extraction | Known plane corner and sampled original pixel verified |
| Alternative layout | Different valid source locations checked in the final focused run |
| Ownership, persistence, stale writes, selection/scene/damage invalidation | API tested |
| Quick PDF scope | Both papers omit full-size masters; calibrated-scope fixture includes masters |
| Live repository-shirt test project | Pouch and pocket-tote overlays, actual patches, mockups, confirmation and both PDF papers generated; original source reviews unchanged |
| Native Edge desktop | Saved garment → recommendations → generated cutting photo/patches/mockup → confirmation → observed A4 download prompt |
| Browser invalid correction | X=400 cm rejected; last confirmed layout and export permission preserved; original X=8 input restored |
| Mobile usability | Edge iPhone SE emulation, 375 × 667: stacked target/source and patch/mockup views, legible controls, confirmation and export area inspected; no physical phone test |

The complete suites ran once. Subsequent narrow refinements added preview lineage/specification invalidation, the stricter physical-master export gate, perspective/alternate tests and UI stale-load guards; those are verified by the final focused run rather than presented as another full-suite result. No failures remain in completed acceptance runs. An early UI fixture exposed an unreturned async handler; returning its promise allowed the rejection path to be awaited correctly. The UI also rejects old-product asset responses.

Browser access initially reported both native windows minimized and the embedded bridge unavailable. The user restored regular Edge. The desktop/mobile checks then succeeded. Developer tools were closed and desktop view restored. No unrelated tabs were changed. No model retraining, paid services, dependency additions or original-app changes occurred.

## Screenshots and renderer evidence

Representative actual browser screenshots (the mobile images include the Edge device-emulation tools):

![Desktop actual panels and mockup](evidence/sprint6/browser-desktop-panels.png)
![Desktop product preview](evidence/sprint6/browser-desktop-mockup.png)
![Mobile target/source stack](evidence/sprint6/browser-mobile-panels.png)
![Mobile actual-fabric mockup](evidence/sprint6/browser-mobile-mockup.png)

The next images are renderer outputs, **not browser screenshots or physical product photographs**:

![All active sizes with synthetic pixel-truth fabric](evidence/sprint6/all-products-synthetic-contact.png)
![Repository-shirt photograph overlay](evidence/sprint6/real-shirt-small_pouch-overlay.png)
![Repository-shirt pocket-tote preview](evidence/sprint6/real-shirt-pocket_tote-mockup.png)

Each active size has a blank scene and synthetic-plaid output in `docs/evidence/sprint6/`. [Render mappings](evidence/sprint6/render-manifest.json) and [live API evidence](evidence/sprint6/live-api.json) record provenance. Raw private runtime logs remain ignored under `docs/runtime/sprint6-*`.

## Limitations and stop point

No physical sewn samples, tape-measured accuracy, load tests, heat protection, pattern grading or finished-product fit was evaluated. Confirmed masks can still contain folds, seams, pockets, labels or mistaken background. Those require user correction. Marker calibration assumes a shared flat plane and does not correct lens distortion. The packing search is conservative and can miss feasible layouts. Numeric edits are supported; drag placement editing is not implemented. Mockups do not predict physically accurate drape or construction.

Sprint 6 stops here. Stitching-guide/LLM integration is not started.

## Changed files and Git

New modules: `cutting_geometry.py`, `cutting_store.py`, `product_mockup.py`, `app/routers/cutting.py`, `web/cutting-review.js`; scene JSON and generator; cutting geometry/API/PDF/UI tests; this report and evidence. Existing recommendation packer adds an optional alternate order; product-library activation checks require complete mockup mapping; existing PDF engine adds reviewed photo/provenance and measurement-scope handling. Relevant UI and progress/scope files connect the flow.

Development branch: `ai-v1/hybrid-panels`. Implementation commit: `56729e7bcb234557a1aa74d1ff04602fff35876c`; verified remote tag: `ai-v1-sprint6-review`. Credentials, model weights, uploads, databases and runtime logs are excluded.
