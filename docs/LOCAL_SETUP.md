# Running EcoStitch locally

Run `./Start-EcoStitch.ps1` (or `./serve.ps1`) from PowerShell in the inner project folder.
Open http://127.0.0.1:8080/ . The API runs at http://127.0.0.1:8000/ .
Both servers bind to loopback and run in hidden background processes. The launcher reuses responding servers.
Startup logs are under `docs/runtime/`.

## Local storage

- Database: `data/ecostitch.sqlite3` (SQLite, schema version 5, WAL transactions).
- Garment originals, processed cutouts, overlays and previews: `data/files/`.
- SQLite initializes and seeds template size charts automatically. No database server, cloud account or API key is required.
- Existing cloud records are untouched and are not automatically imported.
- The local workspace supports separate registered accounts. Dashboard APIs and assets require sign-in. See AUTHENTICATION.md.
- Stop the API before copying the entire `data/` folder for a consistent backup. Copy it back to the same path to restore.
- `ECOSTITCH_DATA_DIR` can select an alternative data directory. Data and runtime logs are ignored by Git.

## Current API

`POST /local/garments`: base64 image plus garment_type and size_label; saves image and UUID record.
`GET /local/garments`: recent saved garments.
`GET /local/garments/{id}`: saved record and panel data.
`GET /local/sizes/{garment_type}`: locally stored template estimates in centimetres.
`GET /local/files/{path}`: local garment assets.
`GET /health`: verifies SQLite access.
Existing preprocessing, panel, preview and PDF routes now use the local repository.

## Development status

The web local workflow has been checked through upload, processing, panel generation and PDF export.
Regression checks use temporary databases and cover persistence, file boundaries, previews, caching, areas and invalid input.
The Flutter services and startup now use the same local API; Flutter compilation/device checks remain pending because the SDK is unavailable here.
For an Android emulator the existing API base is http://10.0.2.2:8000 . Physical-device networking is not configured by this loopback setup.

Areas are computed from standard-size template polygons and quantities, not recovered physical measurements.
Fabric previews are deterministic illustrations, independent of remote AI. They are not evidence of fit.
Source-garment PDFs are schematic overviews. Selected-product PDFs now include full-scale rectangular cutting masters tiled across A4 or Letter pages; see PHOTO_TO_PRODUCT_PHASE.md. Prototype recommendations and a conservative rectangular fit precheck are now implemented. PackingSolver integration and physical cutting validation remain pending.


## Green Meter and recommendations

The former saved-project hero card is now a Green Meter. Uploads and product selections do not count as completed upcycles.

- `GET /local/green-meter`: total kilograms, completed count, contribution history and current default garment weights.
- `GET /local/garments/{id}/recommendations?loss_percent=10`: ranked products passing both the area budget and a conservative layout search.
- `POST /local/garments/{id}/selection`: body `{ "product_id": "mini_tote", "loss_percent": 10 }`; saves the product and placement snapshot.
- `PUT /local/garments/{id}/completion`: body `{ "weight_kg": null }` uses the default estimate; a positive reported weight overrides it. Repeated completion does not create duplicate contributions.
- `DELETE /local/garments/{id}/completion`: removes the contribution and reopens the project.

SQLite schema v2 adds `product_templates`, `garment_weights` and `green_events` without replacing garment records.
Default weights are project estimates, not empirical measurements: t-shirt 0.2 kg, sweater 0.5 kg, pants 0.6 kg, jeans 2 kg, maxi dress 0.4 kg. The jeans default follows the supplied SRS BR-11 example. A reported weight can be entered at completion. Each event snapshots the applied weight, so later changes to defaults do not rewrite history.

The seven prototype products are an everyday tote, mini tote, zip pouch, drawstring bag, envelope cushion cover, scrunchie and patchwork pouch. Cut dimensions include 1 cm seam allowance on each edge. Their required areas include quantities. Templates and additional supplies are shown before selection.

The fit precheck places rectangular cut pieces inside the actual stored template polygons, respecting explicitly permitted 90-degree rotations and excluding overlaps. Positive layouts are checked; the bounded greedy search can miss possible layouts and is not PackingSolver. Fabric reserve is an area budget, not identification of physical damage. Grain direction, material suitability, actual garment dimensions and physical sewing accuracy still need checking. The catalogue is a prototype, not a validated commercial pattern library.

21 tests cover the original local flow plus Green Meter duplicate protection/corrections/undo, the SRS three-jeans/6-kg arithmetic fixture, area-only false matches, concave stock boundaries, and positive layouts across all 30 garment/size combinations. Flutter source uses the same APIs; compilation/device verification remains pending.


## Photo-panel preview (renderer v3)

The **Photo panels** tab now partitions the actual uploaded cutout into visible regions. It no longer stretches the complete photo into every size-template shape or fills missing cloth with a fabricated colour. The pieces retain their original proportions and source pixels. Sleeve/body separation follows visible silhouette gaps where available. Pants use visible waist and leg sections; dresses show upper/lower sections and visible sleeves. No back panel, hidden layer, pocket interior or strap is invented.

Cut positions are heuristic suggestions, not recovered sewing seams. Adjust body edges and the waist split, or the waist/leg split for bottoms. **Reset suggested cuts** restores the automatic positions. Settings persist on the garment. The size/area diagram and product recommendations still use standard-size template estimates; uncalibrated photo regions do not establish physical measurements or fit.

The existing preview POST accepts optional `photo_cuts` with normalized coordinates: `body_left`, `body_right`, `waist_split`, `waistband_split`, `leg_split`. Omitting this field reuses saved settings; `{}` resets to suggestions. The response includes resolved cuts, visible-region metadata, render kind and renderer version. Cache identity includes photo content, garment type, nominal size, cut positions and renderer version. Old repeated-texture previews are regenerated on opening the photo tab. Original images and existing saved projects are preserved.

26 regression checks now include reconstruction of all original visible pixels exactly once, RGB preservation, cut adjustment, empty-image rejection, invalid-cut errors and stale-cache migration. The dress uploaded in the app was also checked through the live UI; changing a waist cut produced a new preview URL, then settings were restored. Flutter source includes the same controls; Flutter build/device verification remains pending.


## Completed photo-to-product web phase (2026-12-03)

See [PHOTO_TO_PRODUCT_PHASE.md](PHOTO_TO_PRODUCT_PHASE.md) for the revised scope,
product blueprint endpoints, print settings, test coverage and mobile build limits.
The desktop preview toolbar has been removed. The web app adapts to phone, tablet
and desktop viewports. The agreed web phase has six completed milestones;
manual measurement entry is excluded and stitching instructions are deferred.
The current regression suite contains 34 tests.


## Authentication update

See [AUTHENTICATION.md](AUTHENTICATION.md) for accounts, Google OAuth, session
handling and explicit import of projects saved before authentication.
