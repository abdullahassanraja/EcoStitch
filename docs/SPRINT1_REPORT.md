# Sprint 1 — Model 01 integration

Scope: isolated YOLO11n-seg integration, human review, rembg fallback, persistent results and regression testing. No Sprint 2 modules, training, paid services or original application changes.

## Delivered

- Verified local Model 01 weights and frozen five-class mapping/configuration.
- Separate CPU inference environment and reusable worker; existing application dependencies remain isolated.
- Owned prediction/confirmation APIs, original-coordinate masks and polygons, append-only correction history, stale-save protection and downstream confirmation gates.
- Web review with category correction, add/erase brushes, reset and regeneration strategies. Confirmed cutouts feed existing downstream operations.
- Resumable saved projects and local assets, setup instructions and expanded regression coverage.

## Actual evidence

| Check | Result |
|---|---|
| Final AI regression | 117 tests passed in 166.627 seconds |
| Final original regression | 95 tests passed in 127.569 seconds |
| Application environment dependency check | No broken requirements |
| Model environment dependency check | No broken requirements |
| Actual repository photo inference | short_sleeve_top, confidence 0.947919, 474 × 315, 44,238 foreground pixels |
| Persistent YOLO worker | Reused for successive actual predictions |
| Actual rembg fallback | u2net; same 474 × 315 dimensions, 44,239 foreground pixels |
| Browser review | Category correction, erase brush, confirmation, regeneration and panel-button gating observed |
| Restart and live downstream check | Confirmation survived restart; authenticated panel generation HTTP 200 |
| Durable correction records | Separate edited-mask/category correction and subsequent fallback confirmation verified in SQLite |

The original prediction ID remained unchanged after corrections and regeneration. Tests cover ownership, unsupported categories, original coordinates, holes, invalid masks, missing/checksum-invalid weights, fallback failures, concurrency, stale saves, cache invalidation and downstream gates. Early regression failures were corrected before the final passing run.

## Limits and interpretation

The repository photo's held-out status is unknown. Its confidence and pixel counts demonstrate execution, not segmentation accuracy. The supplied package reports mean IoU 0.919603 versus rembg 0.761282 on its 500-image test set; those historical results were not reproduced in this sprint. No new accuracy or generalization claim is made.

Browser automation's file upload timed out; the actual upload was completed through the authenticated API, followed by browser review of the saved project. Final browser automation also became unavailable. Panel generation is covered by API regression tests; completion of the final browser panel click could not be observed. Mobile clients and broad device/accessibility coverage were not validated. Appearance, segmentation and size-based measurements require human review. Full-garment accuracy, unseen photos and CPU latency benchmarking need a separate evaluation set and controlled runs.

## Recommendation

Review the isolated application at http://127.0.0.1:8081/ and retain the original application as the stable baseline. Back up `data/` and retain the local model package. Validate representative user garments before deployment. Sprint 2 remains pending explicit approval. Installation and API details are in `MODEL01_INTEGRATION.md`.

## Requested display adjustment

After the sprint integration commit, the review layout was compacted: the duplicate cutout preview is hidden during review, desktop controls sit beside the image, and the editor image is limited to the viewport height. On narrow screens the complete image appears before the controls at 30% of viewport height. Only display sizing changes; mask coordinates and saved resolution are unchanged. The stylesheet URL was versioned to refresh cached styles. Browser automation remained unavailable, so the final visual appearance needs user confirmation after reloading.

## Visual refinement

Transformation screens now use rounded black buttons with white labels and lime arrow/selection accents, scoped away from dashboard and marketplace. Review retains equal desktop image/control columns and a stacked phone layout. Optional outline and regeneration controls are collapsed into native details sections; category and confirmation remain prominent. Existing control IDs and event wiring were retained. HTML IDs, JavaScript syntax and stylesheet structure were checked; final browser rendering remains unverified due to the browser automation outage.
