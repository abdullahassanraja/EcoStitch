# Core workflow progress (2026-10-26)

The local web workflow now uses SQLite and local files instead of Supabase.

| Feature | Status | Evidence / remaining work |
|---|---|---|
| Photo upload and local persistence | Done for local web | Real sample upload saved; records survived API restart |
| Background removal | Done for local sample workflow | Actual rembg RGBA cutout returned and stored |
| Standard-size chart | Done for local templates | SQLite-seeded chart, units labelled cm and estimates |
| Panel geometry and showcase | Done for current templates | Backend outlines shared across clients; all 30 type/size combinations checked |
| Panel-area calculation | Done for template estimates | Polygon area × quantity; cm² and m² returned and displayed |
| Local saved-project reopening | Done for web | Dashboard reads SQLite and opens saved panels |
| Photo-panel preview and caching | Done for visible photo regions | Real source pixels partitioned without repetition, adjustable cuts, versioned cache; back/hidden pieces are not inferred |
| Schematic PDF export | Done for backend/web | PDF generated and browser download verified |
| Flutter mobile services | Implemented; compilation pending | Local API migration in source; SDK unavailable in this environment |
| Product recommendations | Done for prototype catalogue | Seven local templates, area reserve, ranking, conservative positive-fit precheck and saved selection |
| Green Meter | Done for local completion events | Estimated/reported kg, contribution history, idempotent completion and undo |
| Geometric fit / full-scale cutting patterns | Pending | Area alone is insufficient to verify target-piece placement |
| Garment classification and registered accounts | Pending | Type remains user-selected; workspace is single-user/local |

26 automated local checks passed using temporary test databases. A live sample was also
processed and saved; reopening after a backend process restart retained its five panels.
These checks do not establish complete acceptance of all fifteen SRS modules or physical cutting accuracy.

See LOCAL_SETUP.md for startup, data paths and backup instructions. Historical audit reports
remain snapshots of the earlier cloud-backed implementation and should not be used as current totals.


## Revised phase completion (2026-12-03)

The agreed local web photo-to-product phase is complete. Manual measurement
entry was dropped. Database-size panel estimates drive fabric calculations;
category compatibility, area and polygon placement checks drive recommendations.
Selected-product panels and A4/Letter tiled PDF masters are now implemented.
Stitching instructions are optional and on hold. See PHOTO_TO_PRODUCT_PHASE.md.
34 regression checks and browser upload/download/reopen/reset checks passed.
Flutter source is updated but remains uncompiled without an installed Flutter SDK.
The earlier rows above are historical; they do not describe the new product PDF.
