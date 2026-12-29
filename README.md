# EcoStitch

Give an old garment a second life. EcoStitch combines a responsive web workspace,
a local FastAPI backend and Flutter application source for garment upcycling.

## EcoStitch AI V1 screenshots

| Dashboard | Garment and mask review |
| --- | --- |
| ![Signed-in dashboard with recent projects](docs/evidence/appendix-d/D.02-signed-in-dashboard.png) | ![Maroon maxi dress with its segmentation mask](docs/evidence/appendix-d/D.04-garment-category-and-mask-review.png) |
| **Tote preview and cutting layout** | **Marketplace** |
| ![Tote panels and their placements on the maxi dress](docs/evidence/appendix-d/D.14-selected-product-panels-and-placement-map.png) | ![Marketplace with published upcycled listings](docs/evidence/appendix-d/EcoStitch-Marketplace.png) |

[Browse the full Appendix D screenshot set](docs/evidence/appendix-d).

## Current features

- Sustainability landing page with linked UNEP textile-waste estimates.
- Email/password accounts and Google sign-in, private project dashboards and
  per-account project, image, PDF and Green Meter access controls.
- Profile settings, Google full-name confirmation, password changes, SMTP-backed
  password recovery and email verification.
- Photo upload, background removal and adjustable visible photo-panel previews.
- Database-size panel dimensions and estimated usable fabric area with reserve.
- Seven prototype product templates filtered by garment category, fabric area and
  non-overlapping placement checks inside source panel polygons.
- Selected-product cutting panels, dimensions, quantities and seam allowances.
- A4/Letter PDFs with source layouts and full-size tiled rectangular masters.
- Completed-upcycle weight tracking, history and undo.
- Marketplace Phase 1: private drafts, published product listings, seller
  collections, search/filter/sort and owner editing/archive/restore.

The web flow is verified. Flutter source is updated, but mobile compilation,
platform Google OAuth configuration and device verification remain pending.

## Run locally on Windows

Requires Python 3.11 and Node.js for optional JavaScript syntax checks.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
./Start-EcoStitch.ps1
```

Open http://127.0.0.1:8080/ . The API runs at http://127.0.0.1:8000/ .
The launcher starts both services in the background and reuses responding servers.
The first background-removal run may download its model and take longer.

SQLite schema and size templates initialize automatically. No Supabase or Firebase
account is required. Storage defaults to `data/`; use `ECOSTITCH_DATA_DIR` to change
it. Never commit that directory, private credentials or uploaded garment photos.

## Authentication

Email accounts work locally. To enable Google, set these values in the private
`.env` file and register the exact callback in your Google OAuth Web client:

```dotenv
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback
FRONTEND_URL=http://127.0.0.1:8080
COOKIE_SECURE=false
```

The first account can explicitly import projects created before accounts existed.
Other accounts begin with their own empty workspace. For hosted deployments use
HTTPS, Secure cookies, configured production origins and persistent storage.

See [authentication setup](docs/AUTHENTICATION.md) and
[local setup and backups](docs/LOCAL_SETUP.md).

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s test -p "test_*.py" -q
node --check web/auth.js
node --check web/app.js
node --check web/impact.js
```

68 automated checks cover geometry, image previews, local persistence,
recommendations, product PDFs, authentication and account isolation. Tests use
temporary databases. Browser checks cover sign-up/sign-in/logout, session restore,
authenticated photo upload through PDF download and 320/390/768/1440 px layouts.
Google browser sign-in was also completed through the live account chooser.

## Repository layout

| Path | Purpose |
|---|---|
| `app/` | FastAPI routes, authentication, SQLite, processing and PDF services |
| `web/` | Responsive landing page and signed-in workspace |
| `lib/` | Flutter application source |
| `assets/` | Application logos |
| `test/` | Automated regression checks |
| `docs/` | Current setup and feature notes |

For Flutter, run `flutter pub get`, `flutter analyze` and device builds on a machine
with the Flutter SDK. Android/iOS Google sign-in requires platform OAuth clients
in addition to the web client. Current platform folders are partial source
scaffolding; verify and complete generated Flutter project files before release.

## Practical limits

Fabric dimensions and areas are standard-size estimates, not physical photo
measurements. Photo cuts display visible source pixels and do not reconstruct
hidden sewing seams or change the size-based stock geometry. Placement search is
conservative and can miss feasible layouts. Check actual garment dimensions,
fabric condition, grain/stretch and PDF print calibration before cutting.
Product templates are prototypes; step-by-step sewing instructions are deferred.

See [photo-to-product phase](docs/PHOTO_TO_PRODUCT_PHASE.md) for details.


Marketplace work is phased: see [Marketplace roadmap](docs/MARKETPLACE_PHASES.md).
Orders, cash on delivery and moderation are next phases.
