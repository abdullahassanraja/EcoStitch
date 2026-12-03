# Photo to product phase

Scope: local upload -> database size panels -> usable area -> compatible product
recommendations -> selected-product cut panels -> A4/Letter PDF. Manual
measurement entry is excluded. Sewing instructions are optional and deferred.

## Implementation

- Complete size panel templates are persisted in SQLite `size_panel_templates`.
  Geometry, area, UI dimensions and source placement checks use these dimensions.
  Existing saved projects retain their panel snapshot until regenerated.
- Reserve is an area budget (0-50%). It does not locate damaged fabric within
  panels. Garment-category compatibility rules are conservative assumptions;
  no material classifier or physical fabric certification is claimed.
- Every recommended product passes the area budget and a bounded non-overlap
  rectangle placement search in source template polygons. This search can miss fits.
- Products show fit explanations and excluded options show their reason.
- Selected products have labeled rectangular cutting panels, cut quantities,
  finished/cut dimensions and 1 cm seam allowance on every edge.
- `GET /local/garments/{id}/product-blueprint` returns the validated blueprint.
- `GET /local/garments/{id}/product-pattern.pdf?paper=A4|Letter` exports the same
  selected product. Missing, incompatible or stale selections return a conflict.
- PDF contains a source layout overview, material/tool list and actual-size
  rectangular masters tiled with 1 cm overlap. Print at 100% without fit-to-page;
  measure the 5 cm calibration square. One master is provided per panel type;
  cut the quantity printed on it. Layout overview pages are scaled, not masters.
- Web PDF download and Flutter PDF share both use the backend exporter.
- Preview toolbar removed. Web viewport supports phones, tablets and desktop.

## Limits

Size dimensions and fabric availability are estimates, not photo measurements.
Photo cuts display visible source pixels and do not reconstruct hidden seams or
change template area. Users still check garment dimensions, stretch, grain,
condition and print calibration before cutting. Product designs use simple
prototype cut dimensions; sewing instructions remain deferred.

## Verification

Run `.venv/Scripts/python.exe -m unittest discover -s test -p "test_*.py" -q`.
The suite has 34 checks, including all seven product exports on both paper sizes,
selection persistence, source invalidation, compatibility and database dimensions.
Browser checks cover photo upload through product PDF, saved project reopening,
new project reset and 320/390/768/1440 pixel layouts. Runtime artifacts stay ignored.
Flutter changes require `flutter pub get`, `flutter analyze`, device testing and
an Android/iOS build on a machine with the Flutter SDK. The SDK is absent here.

## GitHub

Keep `.env`, `data/`, virtual environments, runtime outputs and recovery copies
out of commits. `.env.example` is the configuration template. Never upload local
garment photos or SQLite databases. Only source, app assets, tests and current setup notes belong in the repository;
connect the intended GitHub remote when ready to publish.
