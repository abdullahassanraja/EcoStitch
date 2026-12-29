# EcoStitch AI V1 — Project report and technical handover

## 1. Executive summary

EcoStitch is a BS Data Science final-year project that helps users turn an existing garment into a smaller, feasible sewing project. AI assists with identifying the garment, tracing its shape, finding landmarks and suspected damage, and ranking possible fabric types. The user reviews these results before EcoStitch uses them to suggest products, check placements, and prepare a project PDF and stitching guide.

The current system is a local-first web application. It supports five source garment categories, 12 verified product options for new projects, a private project workspace, and a Green Meter that records completed upcycles. Marketplace and hosted virtual try-on are separate features. The original V0 application remains a separate baseline.

This report describes the **current AI V1 working checkout**, which contains local changes beyond commit `528fd66` on `ai-v1/hybrid-panels`. Sprint reports and test totals describe the builds on which those checks ran. No full regression, physical sewing trial, or live hosted inference was performed for this documentation task. Some older reports describe superseded screens or earlier defaults. Use the code and current configuration as the implementation authority, and read those reports for historical evidence.

## 2. Delivery history

| Work | Delivered outcome | Evidence and open items |
| --- | --- | --- |
| Sprint 0 · Isolation | Separate V1 app, ports, dependencies, model artifacts, data and cookies. Original checkpoint `fba4479`. | [Sprint 0 report](SPRINT0_REPORT.md) |
| Sprint 1 · Segmentation | Frozen multiclass YOLO11n-seg, rembg fallback, original predictions and editable category/mask confirmations. | [Sprint 1 report](SPRINT1_REPORT.md). Later workflow verification covered all five categories. |
| Sprint 2 · Measurements | Frozen Model 02B, draggable landmarks, geometric fallback, standard sizes, printable ArUco marker, perspective correction and manual measurements. | [Sprint 2 report](SPRINT2_REPORT.md). Synthetic calibration and real-photo smoke documented. Tape comparison remains pending. |
| Sprint 3 · Damage | Four defect classes, editable masks, clearance and union of confirmed exclusions, visible usable area and persistence. | [Sprint 3 report](SPRINT3_REPORT.md). Whole-garment damage accuracy remains unmeasured. |
| Sprint 4 · Fabric | Frozen CLIP and classifier, top-three results, manual/unknown selection and separate confirmation. | [Sprint 4 report](SPRINT4_REPORT.md). Material appearance still requires a physical check. |
| Hybrid panels | Five garment templates, mask-limited cutting regions, stable IDs, plain pattern sheet, fitted aspect ratios and a separate cutting review. | [Hybrid panel report](HYBRID_PANELS_REPORT.md), [Pattern View report](PATTERN_VIEW_REPORT.md) |
| Sprint 5 · Recommendations | Made the existing recommendation flow discoverable. Reusable specs, geometric filters, target panels, images and source placement preview. | [Sprint 5 report](SPRINT5_REPORT.md), [Product overlay report](PRODUCT_OVERLAY_REPORT.md). Current activation rules distinguish cuttable products from prototypes. |
| Sprint 6 · Cutting and mockups | Expanded the catalogue. Validated layouts, projective texture extraction, shared OpenCV mockup engine and A4/Letter export. | [Sprint 6 report](SPRINT6_REPORT.md), [Catalogue expansion](CATALOGUE_EXPANSION_REPORT.md). No physical sewing validation. |
| Sprint 7 · Stitching | Reviewed English guides and tested optional local Qwen personalization. Finish now opens the stored guide by default in a dialog. | [Sprint 7 report](SPRINT7_REPORT.md). The local personalization UI is deferred. |
| Sprint 10 · Virtual try-on | Real hosted inference gate, independent private studio, saved comparison, download, rename and deletion. | [Sprint 10 report](SPRINT10_REPORT.md). Actual tops inference verified at that checkpoint. Bottoms hit quota and one-pieces was untested. |
| UX and account improvements | Compact landing and authentication screens, collapsible side navigation, dashboard, Green Meter, simpler marketplace copy and nine-stage upcycling flow. Added current-stage restore, progress feedback, an editable Finish title and a branded project PDF. Green Meter now leads with “Your impact on a greener world” and dark-mode summary cards match the history cards. | [Progress log](../PROGRESS.md), [Upcycling UX report](UPCYCLING_UX_REPORT.md) |

Sprint numbers reflect recorded authorizations. There is no separate completion claim here for Sprints 8 or 9.

## 3. Architecture and runtime

```mermaid
flowchart LR
    B[Browser on 8081] --> A[FastAPI on 8001]
    A --> D[(SQLite metadata)]
    A --> F[Local files and generated assets]
    A --> W[Isolated local model workers]
    W --> Y[YOLO segmentation, pose and damage]
    W --> C[CLIP and fabric classifier]
    A --> R[Geometry, recommendations, OpenCV and PDF services]
    A --> G[Stored stitching guides]
    G -. optional local personalization .-> O[Ollama on loopback]
    A --> T[Scoped try-on worker]
    T --> H[Official FASHN Space]
```

| Layer | Source and responsibility |
| --- | --- |
| Presentation | [Web entry](../web/index.html), [workspace controller](../web/app.js), [workflow controller](../web/upcycling.js) and stage modules. Static HTML, CSS and JavaScript with responsive desktop/mobile layouts and light/dark themes. |
| API | [FastAPI entry](../app/main.py) and [routers](../app/routers). Account checks, project/file isolation, validated payloads and stage gateways. Interactive contract at [V1 API docs](http://127.0.0.1:8001/docs) when the API is running. |
| Local persistence | [SQLite store](../app/services/local_store.py), domain stores and binary files on disk. Foreign keys enabled, WAL journaling and runtime schema creation. Base store sets `PRAGMA user_version=9`. |
| Inference | [Worker scripts](../scripts), [frozen configurations and model cards](../config), lazy/isolated inference and shared heavy-work limits. Weights and user data stay outside source control. |
| Geometry and output | [Panel geometry](../app/services/panel_geometry.py), [cutting geometry](../app/services/cutting_geometry.py), [mockups](../app/services/product_mockup.py) and [project PDF](../app/services/project_pdf.py). |
| Native and legacy | Flutter source and the original size/rembg flow remain in the repository family. The current V1 acceptance evidence is for web and API. Native builds and end-to-end device parity remain pending. |

| Environment | Web | API | Storage and isolation |
| --- | --- | --- | --- |
| AI V1 | `127.0.0.1:8081` | `127.0.0.1:8001` | V1 `.env`, `.venv`, `data/ecostitch.sqlite3`, independent cookies, and private try-on files on E: by default |
| Original V0 | `127.0.0.1:8080` | `127.0.0.1:8000` | Original environment, accounts, data and launcher |

## 4. Upcycling workflow

```mermaid
flowchart LR
    U[Upload] --> S[Confirm garment and mask]
    S --> M[Confirm measurements]
    M --> D[Confirm damage review]
    D --> F[Confirm fabric]
    F --> P[Confirm available panels]
    P --> R[Select product]
    R --> C[Review and confirm layout]
    C --> E[Finish, guide and PDF]
    E --> I[Record completion in Green Meter]
```

| Stage | Behavior and saved outcome |
| --- | --- |
| Upload | Selecting a photo starts background preparation and segmentation. Continue shows a loading state for at least three seconds before revealing results. Retry restores image selection. Request/version guards prevent a superseded photo's result from becoming the current review. |
| Garment | Review the detected class and mask, edit the mask or correct the category, then confirm. Segmentation inference and the user-confirmed mask are separate records. |
| Measurements | Review and drag landmark anchors. Quick chooses a standard size, Accurate requires a reliable ArUco marker in the garment plane, and Manual accepts user-entered dimensions. Recalculate after corrections. No initial size-entry screen is required before Upload. |
| Damage | Review suspicious areas and add, remove, edit or regenerate regions. Explicitly confirm even when no damage is found. Confirmed exclusions and clearance are combined and clipped to the garment mask. Overlap is counted once. |
| Fabric | Review top matching appearances, choose another class, or mark Unknown. Fabric changes leave earlier inference and confirmations intact, while downstream product suitability and selection can change. |
| Panels | Plain Pattern View shows front/back illustrative pieces when applicable, with IDs, dimensions and an inspector. Cutting review shows the actual confirmed visible pieces and their usable dimensions, constrained by the mask, damage and clearance. Selecting or viewing an illustrative panel cannot create cutting stock. |
| Products | Show compatible products with reference thumbnails and clean target patterns. Report area, suitability or placement as the reason when relevant. A previous selection needs revalidation if its inputs change. |
| Preview | Show target panels beside placements mapped onto the saved source panels. An actual-photo overlay is separately available in the cutting API. Validate every placement, prefer bottom-first and left-aligned fitting when possible, and generate patches and an illustrative mockup only from verified placements. |
| Finish | Edit the project title inline, open a stored stitching guide in a dialog, download the named project PDF, and explicitly complete the upcycle. A centered completion message shows the estimated or supplied saved weight. |

**Source classes and parts.** Short-sleeve top and long-sleeve top use body and sleeves. Trousers use upper section and two legs. Sleeved dress uses bodice, skirt and sleeves. Sleeveless dress uses bodice and skirt. Side labels follow the available orientation evidence. Panel boundaries are organizational guides derived from visible geometry and landmarks, with geometric fallback where needed. The dress Quick-scale correction uses the full bodice and skirt length as the dress reference. Existing saved measurements may need recalculation to pick up that correction.

**Revision rules.** The next stage consumes the current confirmation for the preceding stage. A mask, landmark or damage correction can invalidate dependent results. A new product or changed source signature requires the cutting preview and stitching data to be rechecked. The browser restores the last route/stage for the signed-in user in the current tab via session storage. Server-side confirmations, rather than browser navigation state, decide whether a result can be reused.

## 5. Model inventory and evaluation evidence

| Model | Runtime contract and fallback | Recorded evaluation |
| --- | --- | --- |
| Model 01 · YOLO11n-seg | Five-class frozen model with mask plus category hypothesis. Classes are short-sleeve top, long-sleeve top, trousers, sleeved dress and sleeveless dress. rembg and manual review cover missing or unusable predictions. | Archived DeepFashion2 multiclass package reports 4,000 train, 500 validation and 500 test images, seed 42. Mask precision **78.97%**, recall **76.60%**, mAP50 **83.32%**, mAP50–95 **75.73%**. The package comparison reports mean IoU **0.9196** for YOLO and **0.7613** for rembg. Archived CPU means **162 ms** and **1,439 ms** respectively. [Model card](../config/model01/test_model_card.json) · [Integration evidence](SPRINT1_REPORT.md) |
| Model 02B · YOLO11n-pose | Exported `[16, 3]` essential-point schema with class-specific applicable anchors, source pose classes mapped to five garment shapes. The raw DeepFashion2 trousers class has 14 landmarks. Geometric anchors fill missing/unreliable points and can be corrected. | Archive reports 513 instances and 2,961 visible landmarks, with **77.78%** detector recall, **71.26%** point coverage, **61.60%** PCK@0.05, **68.09%** PCK@0.10 and **0.0344** conditional NME for 02B. The geometry-on-02B comparator reports **43.09%**, **66.23%** and **0.0674** for the last three metrics. [Model card](../config/model02/test_model_card.json) · [Pose schema](../config/model02/pose_schema.json) |
| Model 03B · YOLO11s-seg | Holes, stains, needle marks and missing yarn. Frozen selection uses full images, confidence 0.05, NMS IoU 0.7, size 640, up to 300 detections and retina masks. Manual inspection remains available if inference fails. | FabriD V5 held-out comparison has 443 images, including 120 clean. The selected model produced a **20% clean-image false-positive rate** on that split. The original nano setting at confidence 0.25 produced **1.67%** there. The confidence settings differ. This comparison establishes the need for review, not garment-wide accuracy. [Model card](../config/model03/test_model_card.json) · [Sprint 3](SPRINT3_REPORT.md) |
| Model 04 · CLIP ViT-B/32 + logistic regression | Frozen RGB preprocessing and 224 × 224 input. Cotton, cotton blend, denim, polyester, silk, viscose and wool. Scores rank appearance. Manual selection and Unknown remain available. | Archive reports **59.90%** accuracy, **88.32%** top-three accuracy, **59.37%** macro-F1 and **91.47%** denim F1. [Model card](../config/model04/test_model_card.json) · [Sprint 4](SPRINT4_REPORT.md) |

These are archived package metrics, not reruns on the latest application checkout. Model provenance and checksums are available in the versioned configs and integration notes. The application reports establish that the packaged models ran on representative inputs. They do not establish ground-truth performance on future user photos. Confirm original dataset access, licenses, split/group lineage and redistribution rights before publishing any training artifacts. An integration smoke result does not substitute for an annotated held-out set.

### Measurement modes

| Mode | Scale source | Interpretation |
| --- | --- | --- |
| Quick | Selected or default size template and corrected photo anchors | Estimated centimeters and cm². A bad category, size, pose or segmentation can skew both. |
| Accurate | Printed marker of known size, reliable detection and confirmed shared plane. Projective transform maps image coordinates to a metric plane. | Planar estimate conditional on marker size, print scale, flat fabric and image quality. Invalid or missing markers fall back to Quick or Manual. |
| Manual | User-entered physical dimensions and mapped photo geometry | Entered dimensions carry manual provenance. Other local panel dimensions still inherit the image geometry assumptions. |

The two Sprint 2 synthetic scenes use a known 15 × 20 cm face. The estimates were **15.017 × 20.023 cm, 300.694 cm²** frontoparallel and **15.128 × 20.136 cm, 303.750 cm²** under perspective warp. The known area was **300 cm²**. These are render-based calibration checks. A real folded garment, edge lens distortion, a wrong print size or an off-plane marker can produce larger errors. [Synthetic procedure and results](SPRINT2_REPORT.md#synthetic-calibration-results)

## 6. Catalogue, cutting and output contracts

The [catalogue](../config/product_panels.json) contains **43 entries**, including sizes/variants, the child-shirt prototype, and the 40 requested product types. It has **13 active specification entries** and **30 planned entries**. Pocket tote remains an active historical spec for reopening existing selections and is excluded for new recommendations. That leaves **12 new-project verified entries**. Which entries a user actually sees depends on fabric suitability and fit.

| Category | Verified options for new projects | Planned |
| --- | --- | --- |
| Bags | Everyday tote, Mini tote, Zip pouch in Regular and Small | Pencil case, coin purse, drawstring bag, sling bag, phone sleeve |
| Clothing | — | Vest, crop top, sleeveless top, shorts, mini skirt, cropped jacket, bolero jacket, apron, child's shirt |
| Wearable accessories | Scarf | Fingerless gloves, mittens, socks, beanie, headband, scrunchie, bucket hat |
| Home | Envelope cushion cover, placemat, coaster, table runner | Fabric basket, oven mitt, tissue holder, wall organizer |
| Scrap | Bookmark, card wallet, patchwork patch | Keychain, fabric bracelet, glasses case, cable organizer, denim flower |

Shorts, vest and child's shirt can appear in the separate prototype planning path when a conservative preview fits. They are not verified cutting, sewing or mockup products. Fitted/stretch-dependent products need grading, ease, seam matching and fit checks. The protective oven mitt remains planned until safety can be established.

**Fit rules.** The web requests a 1% area reserve, while legacy API callers that omit the value still receive the 10% API default. Area is a first filter. The packer then checks every required instance against saved usable geometry, rotation rules, holes and non-overlap. If the default bounded search fails, the system tries other search orders. Rejection explains what the search found, and does not prove packing is impossible. Predicted or manually selected fabric appearance informs compatibility. Strength, grain, stretch and actual material condition still require inspection.

**Back plans.** Maxi-dress planning may use estimated back bodice and skirt outlines to identify more possibilities. These results are kept separate from verified candidates. The one-photo workflow cannot confirm hidden back dimensions, damage or seams. Unseen stock cannot enter a confirmed layout or generated fabric patch.

**Geometry and imagery.** Source regions remain in photo coordinates with a measurement projection. A target placement uses its source stock ID, target piece instance ID, rotation and coordinates. Validation protects quantity, bounds, clearance and non-overlap. Product-specific blank scene masks and quadrilaterals map extracted pixels into one shared OpenCV renderer. Template images and decorative reference photos are separate from live previews. Mockup shape, folds and shadows illustrate a product idea without establishing drape, sewing fit, color under other lighting or actual construction quality.

**PDF and stitching.** The project PDF includes title, original photograph, available confirmed segmentation and source panels, target patterns and mapping, preview assets and stored sewing steps when available. It uses the EcoStitch logo on each page and the frontend converts the project title into a download filename. A4 and Letter are supported by the export service. Confirmed Accurate calibration is required for physical-size masters, which include a 5 cm print check. Quick and Manual outputs are review documents. Public-facing stitching uses the stored English guide with tools, exact selected panel quantities, seam allowances, assembly order and finishing instructions. Missing historical assets should be shown as unavailable.

## 7. Adjacent features

- **Landing and dashboard.** Existing brand, photography and themes, fixed landing navigation, a single primary hero action, sidebar with project and account navigation, recent garment thumbnails and readable project statuses. The workspace sidebar starts open on desktop Dashboard and supports collapsing elsewhere. Theme and account controls live together in the sidebar. Authenticated route restoration is session-scoped.
- **Accounts.** Registration, email/password login, Google login, profile name and password changes. Verification and recovery depend on configured mail. Google OAuth requires an exact registered redirect URI. Private project or file access requires an authenticated owner.
- **Green Meter.** One contribution per completed source garment. Shows total kilograms, completed count, count using estimated weights, and history with estimate/reported provenance. A user-reported weight can override the seeded project assumption. These numbers do not measure carbon emissions or establish landfill diversion. Undo is absent from the Green Meter interface. The existing server reversal path remains for compatibility.
- **Marketplace.** Lists, filters and displays products with photos, price, stock and short descriptions. Supports seller ownership, drafts, publishing, archive/restore, COD orders, status events and administration/reporting backends. The simplified listing UI omits the report control and redundant seller button. Provider licensing and required credits belong in maintained asset provenance. The local flow does not establish commercial payment, shipping, seller identity or physical fulfillment.
- **Virtual Try-On.** Full page opens the studio directly. Equal person and garment upload areas stack on mobile. Category is tops, bottoms or one-pieces. Photo type is flat-lay or model. A submission-time prompt asks for permission and discloses the external FASHN Space before sending photos. The submit payload records explicit consent. The backend queue handles one pending job per owner and up to three globally. It is single-process, with a 180-second inference timeout, 240-second worker bound and zero automatic resubmissions. Queued and processing states are real job states. Completed history uses final thumbnails, with named before/after previews, a date, save/download and local deletion. Local deletion does not control the external provider's retention.

## 8. Database and document schemas

The authoritative SQLite DDL is in the [base store](../app/services/local_store.py) and the linked domain stores below. Text dates are generally UTC ISO-8601 strings. Session and token expiries are integer timestamps. IDs are text identifiers. Most analysis tables have a JSON `document` column to store versioned output and correction metadata. Optional fields may be absent on older projects. Review tables initialize as their features are used.

### Core, account and impact tables

| Table | Primary key | Other columns and constraints |
| --- | --- | --- |
| `garments` | `id` | `document, created_at, updated_at`. Project ownership is inside the document as `user_id`. |
| `mockup_pairs` | `id` | `garment_id` → garments, `document, created_at`. Legacy mockup pairing. |
| `size_standards` | `garment_type, size_label` | JSON `dimensions`, display `position`. |
| `size_panel_templates` | `garment_type, size_label` | JSON `panels`. Standard-size geometry. |
| `product_templates` | `id` | JSON `document`. The current recommendation library loads versioned JSON config. |
| `garment_weights` | `garment_type` | `weight_kg` greater than zero. Seeded assumptions. |
| `green_events` | `garment_id` → garments | `weight_kg, weight_basis, document, created_at, quantity`. Positive weight, quantity fixed at one. |
| `users` | `id` | Unique `email`, `name, password_hash`, unique nullable `google_sub`, `created_at`. |
| `user_profiles` | `user_id` → users | `email_verified, profile_complete, preferences`. |
| `sessions` | `token_hash` | `user_id` → users, `expires_at`. |
| `oauth_states` | `state_hash` | `binding_hash, verifier, expires_at`. |
| `auth_attempts` | `key` | `count, expires_at`. |
| `account_tokens` | `token_hash` | `user_id` → users, `purpose, expires_at`. |
| `asset_owners` | `path` | `user_id` used to authorize local assets. |

[Authentication schema and behavior](../app/services/auth_service.py) · [Green Meter logic](../app/services/green_meter.py)

### Analysis, cutting and try-on tables

| Tables | Common columns and additions | Purpose |
| --- | --- | --- |
| `segmentation_predictions`, `segmentation_confirmations` | `id` PK, `garment_id` FK, `document`. Confirmation also has FK `prediction_id`. | Prediction provenance, masks and explicit correction history |
| `measurement_predictions`, `measurement_confirmations` | `id` PK, `garment_id` FK, `document` | Original and corrected points, method, dimensions, geometry and scale |
| `damage_predictions`, `damage_confirmations` | `id` PK, `garment_id` FK, `document` | Suspicions, corrections, clearance and usable masks |
| `fabric_predictions`, `fabric_confirmations` | `id` PK, `garment_id` FK, `document` | Scores, source hash and confirmed class or Unknown |
| `panel_predictions`, `panel_confirmations` | `id` PK, `garment_id` FK, `document` | Parent IDs, visible partition, per-panel geometry and provenance |
| `cutting_previews` | `id` PK, `garment_id` FK, `document` | Source signature, validated placements, output assets and original/adjusted lineage |
| `stitching_guides` | `id` PK, `garment_id` FK, `signature, document` | Version-bound guide cache, source/choice and generation metadata |
| `try_on_inputs` | `id` PK, `owner_id` FK → users, `category, created_at, paths` | Private prepared person/product JPEG paths, with owner lookup index |
| `try_on_jobs` | `id` PK, `owner_id` FK → users, `input_id` FK → try_on_inputs, `document` | Scoped hosted job state, consent, name, configuration and result metadata |

[Segmentation](../app/services/segmentation_store.py) · [Measurements](../app/services/measurement_store.py) · [Damage](../app/services/damage_store.py) · [Fabric](../app/services/fabric_store.py) · [Panels](../app/services/panel_store.py) · [Cutting](../app/services/cutting_store.py) · [Stitching](../app/services/stitching_store.py) · [Try-on inputs](../app/services/try_on.py) · [Try-on jobs](../app/services/try_on_jobs.py)

### Marketplace tables

| Table | Fields and relationships in addition to `id` PK |
| --- | --- |
| `marketplace_listings` | `seller_id` FK, `title, description, category, price_minor, currency, status, version, created_at, updated_at, available_stock, delivery_fee_minor, moderation_hidden, moderation_reason`. Positive price and nonnegative stock/fee. |
| `marketplace_photos` | `listing_id` FK, `path, position`. |
| `marketplace_orders` | Buyer/seller/listing FKs, `quantity, unit_price_minor, delivery_fee_minor, total_minor, currency, status, payment_status, delivery, snapshot, idempotency_key, request_hash, version, stock_released, tracking, created_at, updated_at`. Unique under buyer and idempotency key. |
| `marketplace_order_events` | `order_id` FK, `actor_role, action, status, created_at`. |
| `marketplace_reports` | Listing and reporter FKs, `reason, details, title_snapshot, status, review_note, reviewer_id, version, created_at, reviewed_at`. Unique under listing and reporter. |
| `marketplace_moderation_events` | Listing and admin FKs, `action, note, created_at`. |

[Listing schema](../app/services/marketplace.py) · [Orders schema](../app/services/orders.py) · [Moderation schema](../app/services/moderation.py)

### Key JSON contracts

| Document | Fields and invariants |
| --- | --- |
| Project | `id, user_id, garment_type, size_label, status, image_url, created_at, updated_at`, plus optional title, current prediction and confirmation IDs, `computed_panels, area_summary, confirmed_fabric, selected_product, cutting_preview_id, cutting_confirmed_id, stitching_guide_id, completed_at`. The project holds the current pointers. Linked analysis rows preserve prior revisions. |
| Segmentation | Prediction metadata and mask/cutout assets. Confirmation contains the referenced prediction, selected category and accepted mask. Coordinates refer to the same original image. |
| Measurements | Point records, a nested `measurements` object, segmentation confirmation, prediction ID and time. Measurement data carries mode, basis, dimensions, calibration and derived areas. Accepted dimensions are tied to the confirmed mask and edited anchors. |
| Damage and fabric | Damage links the preceding review, class masks, manual corrections, exclusions and usable areas. Fabric ties ranked predictions to the source hash and saves the confirmed appearance or null separately. |
| Panels and selection | Panel parents bind revisions. Panel records include a stable ID, descriptive part, geometry, physical dimensions, measured/estimated basis and usable area. Selection snapshots product data, checked layout, source fingerprint, reserve and time. |
| Cutting and stitching | Cutting carries `signature, original_preview_id, source, product_id, layout, patches, mapping, available_stocks, measurement_mode, measurement_basis, calibration, full_size_patterns, assets`. Guide binds `signature` and `cutting_preview_id` and stores `method, choice, guide, fallback_reason` and generation metrics. |
| Product specification | `id, name, category, family, size_label, version, status, recommendation_enabled, pieces, fabric_requirements, stretch_requirements, additional_supplies, difficulty, validation, mockup, assembly_references`. Each active piece has shape, name/label, finished and cut width/height, quantity, rotation and perimeter seam allowance. For the reviewed rectangles, cut dimensions add two allowances per axis. |
| Mockup and guide specification | Mockup scenes define component masks/quads and the exact patch instance associated with each component. Stored guide recipes define tools, safe optional tips and ordered reviewed wording around locked piece/measurement data. |
| Hosted job | `id, owner_id, input_id, project_id, epoch, status, saved, created_at, consent_at, remote_processing_consent, provider, configuration, photo_type, category, message, error_code`. State transitions add timing/result information. User-facing name is optional. |

[Catalogue](../config/product_panels.json) · [Mockup scenes](../config/product_mockups.json) · [Stitching recipes](../config/stitching_guides.json) · [Hosted config](../config/try_on.json)

## 9. API map

Routes below use the AI V1 API on port **8001**. The OpenAPI document at `/openapi.json` contains current field-level validation. Authenticated product, project, image and order requests remain owner- or role-scoped.

| Workflow | Representative routes |
| --- | --- |
| Service | `GET /health`, `GET /docs`, `GET /openapi.json` |
| Account | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`, `GET /auth/google/start`, `GET /auth/google/callback`, `PUT /auth/profile`, `POST /auth/change-password` |
| Local projects | `GET/POST /local/garments`, `GET /local/garments/{id}`, `PUT /local/garments/{id}/name`, `GET /local/files/{path}`, `GET /local/sizes/{type}` |
| AI review | `GET /garments/{id}/{stage}` and `POST /garments/{id}/{stage}/predict` or `/confirm`, for segmentation, measurements, damage, fabric and panels. Measurements and damage also support `/preview`. Panels supports `GET /patterns` under its stage. |
| Calibration | `GET /measurement-marker.svg`, `POST /garments/{id}/measurements/preview` |
| Product workflow | `GET /local/garments/{id}/recommendations`, `POST /local/garments/{id}/selection`, `GET /local/garments/{id}/product-blueprint` |
| Cutting and PDF | `GET/POST /garments/{id}/cutting-review`, `POST /garments/{id}/cutting-review/confirm`, `GET /garments/{id}/cutting-photo-overlay.png?preview_id=…`, `GET /garments/{id}/cutting-pattern.pdf?paper=A4`. The earlier product-pattern route remains. |
| Guide and completion | `GET/POST /garments/{id}/stitching-guide`, `GET /garments/{id}/stitching-guide/stored`, `PUT /local/garments/{id}/completion`, `GET /local/green-meter` |
| Marketplace | `/marketplace/listings`, `/marketplace/orders`, `/marketplace/order-summary`, `/marketplace/sellers/{id}`, `/marketplace/moderation/*` |
| Try-on | `GET /try-on/capabilities`, `GET/POST /try-on/inputs`, `DELETE /try-on/inputs/{id}`, `GET/POST /try-on/jobs`, `GET /try-on/jobs/{id}`, `POST /try-on/jobs/{id}/save`, `PUT /try-on/jobs/{id}/name`, `GET /try-on/jobs/{id}/image` |

Typical responses include 401 for unauthenticated requests, 404 for absent or inaccessible project records, 409 for stage/revision conflicts, and 422 for invalid payloads. A successful try-on submission is HTTP 202. Generation failures appear as job states with a meaningful error.

## 10. Runtime setup and data stewardship

From the AI V1 worktree on Windows, prepare Python 3.11 and the pinned V1 environment following the setup guide. Use the existing private `.env` for an established environment and start only the V1 launcher.

```powershell
.\Start-AI-V1.ps1
Invoke-RestMethod http://127.0.0.1:8001/health
```

Open [the local AI V1 app](http://127.0.0.1:8081/). If either port is occupied, check the responding app and its logs before restarting anything. The launcher writes process records and stdout/stderr under `docs/runtime/`. The older top-level README lists original ports. Use [V1 setup](AI_V1_SETUP.md) for V1, [local backup guidance](LOCAL_SETUP.md) for storage, and [Model 01](MODEL01_INTEGRATION.md) and [Model 02](MODEL02_MEASUREMENTS.md) for package setup. Keep model packages, staging downloads and temporary data on E: when disk constraints apply. Keep environment files, credentials, personal photos, databases and weights out of Git.

For Google login, register the exact V1 callback `http://127.0.0.1:8001/auth/google/callback` in the configured OAuth Web client and set the matching value in the private V1 environment. Keep the frontend URL on 8081. Credentials and provider-side settings are deployment concerns. For try-on, follow the [isolated hosted-worker setup](SPRINT10_SETUP.md). Credentials, if configured, stay server-side. The main API does not need local FASHN weights. For optional local guide work, follow [Ollama setup](STITCHING_SETUP.md). The normal guide flow uses the stored recipe.

Back up the SQLite database using a consistent snapshot or stop the writers before a file-level copy. Back up the matching files tree and the separate private try-on root if that feature is in use. Restore and verify ownership, uploads and export paths on a separate instance before replacing a working environment. Check deployment configuration for HTTPS and secure cookies before exposing the app beyond loopback. Document dataset/asset licenses and external processing disclosures separately from customer-facing descriptions.

## 11. Test evidence and reproducibility

| Checkpoint | Recorded result | Scope and limit |
| --- | --- | --- |
| Frozen model integrations | AI suite counts of 117, 144, 160 and 176 across Sprints 1–4. Original suite recorded 95 at each cited acceptance checkpoint. | Package compatibility, owner checks, manual review and staleness. Individual reports give test details and visual limitations. |
| Sprint 5 | 215 AI Python tests and 95 V0 tests passed. | Recommendation/selection/geometry baseline. Separate mobile acceptance was pending at this checkpoint. |
| Sprint 6 | 235 AI and 95 V0 tests passed. Final focused cutting tests and UI tests passed. | All 12 then-active sizes checked on software fixtures. Physical sewn samples were unavailable. |
| Sprint 7 | 248 AI and 95 V0 tests passed. Final focused 10 and Node 14 passed. | Stored and personalized content, stale checks and fallback. Browser acceptance was deferred to the user at that checkpoint. |
| Local Qwen diagnostic | 34.140 s cold CPU run. About 1,474 MB aggregate peak resident and 1,755 MB private commit. Stored guide 1.124 s and cache hit 0.709 s in documented checks. | One controlled sample with thinking disabled, 4 threads, 2,048 context and 384 output cap. The runtime retains its 2,500 MB free-memory guard and correctly fell back under low memory. |
| Sprint 10 | 259 AI Python, 95 V0 and 22 UI tests passed in its report. | Hosted adapter and ownership, timeouts, quota behavior and desktop/mobile emulation. Tops demo ran in 41.688 s standalone and 24.965 s worker time. Bottoms was quota-limited and one-pieces was not executed. |
| Nine-stage upcycling UX | 263 AI Python, 95 V0 and 24 UI tests passed. | All five categories through recommendations and one synthetic upload-through-Finish path. Visual evidence at 1366 × 768, 1920 × 1080 and 390 × 844 in both themes. Separate dashboard exact-width matrix was incomplete in its redesign report. |
| Current Green Meter styling | 25 Node UI tests passed. The updated HTML and CSS were served on port 8081. | Local automated and HTTP checks. No new browser visual capture. |

To reproduce local checks from the V1 worktree, use temporary test data. Run the V0 suite separately from its own directory and environment.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s test -p "test_*.py" -v
node --test (Get-ChildItem test -Filter '*.test.cjs' | ForEach-Object FullName)
```

Treat live providers and real model runs as separate opt-in checks. Verify owner isolation with two test accounts, test a stale save after changing the upstream confirmation, and use consented or official demo assets for hosted try-on. For browser verification, check keyboard/focus, narrow and wide layouts, image aspect ratios, PDF download and refresh recovery. Historical evidence, test timings and screenshots are indexed in [progress](../PROGRESS.md), [workflow UX](UPCYCLING_UX_REPORT.md) and the individual sprint reports. Some local evidence was deliberately kept off Git.

## 12. Future work and acceptance criteria

| Priority | Work item | Acceptance evidence |
| --- | --- | --- |
| P0 | Create a reproducible release checkpoint from all authorized work, with artifact hashes, environment lock checks, complete V1/V0 regression and a clean demo account. | Exact Git SHA, test logs, recurring startup and restore checks, no credentials or private assets in tracked files. |
| P0 | Independently validate measurement modes on flat physical garments across all five source classes. Gather paired tape measurements and multiple phone views using an accurately printed marker. | Garment-level held-out results with per-dimension bias, mean absolute error, failed-marker rate and uncertainty. Publish sample counts and failure cases. |
| P0 | Capture a separately uploaded back photo and optionally additional visible layers. Confirm their scale, geometry, seams and damage independently. | No duplicated physical stock. Each piece placement has a confirmed image/side ID, and edits to one side invalidate dependent layouts correctly. |
| P0 | Sew representative active products to check tolerances, seam allowances, handling and guide completeness. | Versioned patterns and test sheets with measured finished dimensions, fit or capacity where applicable, and recorded failures. |
| P1 | Build a consented garment-photo test set with independent mask, landmark, damage and fabric labels. Establish group-safe splits and record licensing and annotation procedures. | Per-class metrics, matched rembg comparison, CPU p50/p95, calibration error, detection coverage and failure examples. Keep evaluation frozen until model selection is done. |
| P1 | Improve geometry search and usability for re-selection. Consider grain constraints, larger piece sets and a deterministic polygon-aware search with a bounded runtime. | Reproduce current positive cases, improve known no-fit fixtures and preserve all quantity, non-overlap, damage and clearance invariants. |
| P1 | Activate more simple products after pattern, mockup, guide and PDF checks. Prioritize pencil case, coin purse, drawstring bag and glasses case. | Verified dimensions, allowances, materials, complete rendered mappings, at least one successful cut/sew trial per new family, and a deliberate activation review. |
| P1 | Expand responsive and accessibility tests, including keyboard editing, dialog focus, mobile uploads, screen-edge scrolling, refresh and 1440 px Dashboard. | Recorded desktop/mobile theme matrix, accessibility findings and fixed regressions. |
| P1 | Complete live try-on category validation using authorized public examples when free quota permits. Add service telemetry and keep local history independent of availability. | Tops, bottoms and one-pieces real outputs with latency, quality notes and repeatable quota/failure handling. Document provider retention and version changes. |
| P2 | Reassess optional local guide personalization after stored guides have user feedback. | Repeat cold/warm CPU and RAM benchmarks on the target laptop, compare beginner comprehension and preserve locked dimensions. |
| P2 | Validate marketplace operations, account lifecycle, media rights, privacy/retention and production deployment. Evaluate native builds only after web acceptance. | Staging security and restore checks, separate inventory/payment/shipping policies, real device tests and platform OAuth validation. |
| Deferred | Grade fitted clothing patterns and assess stretch-sensitive or protective products. | Fit, construction, material and applicable safety evidence before activation. |

## 13. FYP evidence summary

| Report dimension | Evidence in this project |
| --- | --- |
| Problem definition | Consumer garment upcycling with manual review, practical limits and reusable product specifications |
| Data science methodology | Frozen checkpoint selection, model cards, test split metrics, baseline comparisons and a clear gap between archived evaluation and deployment generalization |
| Engineering | Modular local inference, distinct V0/V1 environments, reviewed state transitions, revision-bound artifacts and account-scoped storage |
| User experience | Nine-stage flow, editable intermediate results, project recovery, meaningful loading states, printable outputs and separate try-on studio |
| Evaluation | Automated regressions, synthetic geometry/calibration, real model smoke tests, historically verified hosted generation and representative browser evidence |
| Ethics and sustainability | Consent before remote photos, private project ownership, reported/estimated impact provenance, and separate handling of hidden fabric, geometry limitations and mockup uncertainty |

Refer to the [progress log](../PROGRESS.md) for implementation references and release checkpoints, the [academic reference audit](references/ACADEMIC_REFERENCE_AUDIT.md) for literature provenance, and the [IEEE reference list](references/IEEE_REFERENCES.md) for bibliography. This handover records engineering and evaluation evidence. It does not assign an academic grade or certify physical patterns, garment fit or environmental benefits.
