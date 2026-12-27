# Product catalogue expansion

The knowledge base now covers all **40 requested product families**, plus the previously retained child-shirt family: **43 size entries, 12 active / 31 planned**. There are **10 active families** and **31 planned families**; tote and zipper-pouch families each have two active sizes.

## Active entries

| Family | Size | Required cut panels in cm |
| --- | --- | --- |
| Tote | Regular | Body 30×34 ×2; handle 6×46 ×2 |
| Tote | Pocket | Body 14×18 ×2; handle 4×22 ×2 |
| Mini tote | Mini | Body 22×26 ×2; handle 6×30 ×2 |
| Zipper pouch | Regular | Body 22×16 ×2 |
| Zipper pouch | Small | Body 12×10 ×2 |
| Cushion cover | 36 cm | Front 38×38 ×1; back 38×26 ×2 |
| Placemat | Regular | Front/back 42×30 ×2 |
| Coaster | Square | Front/back 12×12 ×2 |
| Table runner | Short | Main panel 82×27 ×1 |
| Scarf | Short | Main panel 92×20 ×1 |
| Bookmark | Regular | Front/back 7×20 ×2 |
| Patchwork patch | Square | Patch 12×12 ×1 |

The first six entries reuse the existing tested rectangle specifications. The last six use reviewed flat rectangle specifications with complete dimensions, quantities and 1 cm edge allowances. Table runner and scarf allowances are double-fold hems (0.5 cm + 0.5 cm per edge); other entries specify joining allowances. Target visualization stays plain white, with labels, cut/finished dimensions and quantity. The existing source overlay and damage-aware packing are preserved.

**Active means a complete, tested geometric specification, not a physically sewn or certified product.** No physical sample, wearer fit, load, durability, heat protection or material performance was tested. Coasters and placemats are general/decorative products with no heat-protection claim. If physical prototype validation is required for production, these entries still need that validation.

## Planned entries (not recommendable)

| Category | Planned families |
| --- | --- |
| Bags | Pencil case, coin purse, drawstring bag, sling bag, phone sleeve |
| Clothing | Vest, crop top, sleeveless top, shorts, mini skirt, cropped jacket, bolero jacket, apron; retained child's shirt |
| Wearable accessories | Fingerless gloves, mittens, socks, beanie, headband, scrunchie, bucket hat |
| Home accessories | Fabric basket, oven mitt, tissue holder, wall organizer |
| Scrap products | Keychain, cardholder, fabric bracelet, glasses case, cable organizer, denim flower |

Previously displayed shorts/vest/child-shirt prototypes are now planned under the user's stricter validation requirement. Their existing outlines are retained for future work. Other planned entries record draft panel types/quantities, intended sizing, supplies, difficulty and requirements, with unvalidated dimensions/allowances explicitly null. These draft quantities may change during drafting. No missing dimensions or stretch percentages are invented.

Fit-dependent garments, shaped accessories, closures, elastic recovery, lining/stabilizer combinations and safety-dependent construction need additional validation. Oven mitts remain planned and require certified heat-rated insulation/testing; ordinary garment scraps alone are not assumed safe. No stretch-dependent design is activated merely from a fiber appearance prediction.

## Activation and persistence

`app/services/product_library.py` loads `config/product_panels.json` and fails closed. A product needs active status, explicit recommendation permission, the recorded geometry checks, complete positive dimensions/quantities, consistent edge allowances, stable-material requirements and a supported rectangle construction. A prototype or unverified stretch requirement prevents activation. Merely changing planned status is insufficient.

Only the active subset reaches database-backed recommendations. Old planned or retired database rows cannot reappear. New planned selections and stale saved planned selections/blueprints are rejected. No database rows or existing source code were deleted.

Per-garment recommendation still requires the existing upstream confirmations and actual usable-fabric geometry. Bounds, separate remnants, damage holes, fabric suitability and reserve budgets are checked before a candidate is returned. Available material is not increased by illustrations or hidden front/back layers. Measurement basis is unchanged. Unknown fabric remains conditional on manual physical suitability checking; appearance never verifies weave, stretch, strength or composition. The greedy search can miss possible layouts; area alone is insufficient.

## Actual verification

| Check | Result |
| --- | --- |
| Family completeness, activation gates, tampered/planned records, active fit and damage exclusion | 7 Python tests passed / 0.379 s |
| Existing catalogue/material/narrow-stock checks | 7 passed / 0.762 s |
| Retained planned-outline, rotation and mirror tests | 3 passed / 0.122 s |
| Active selection/blueprint/export/persistence regression | 8 passed / 100.106 s |
| Planned and stale saved selection API rejection | 1 passed / 13.702 s |
| Recommendation/packing/impact regression across source types and sizes | 8 passed / 84.789 s |
| White panel renderer, overlay, aspect ratios and interaction tests | 9 Node tests passed / 399.528 ms |
| Live app API on repository-shirt test project | New coaster/bookmark/patch candidates returned; planned entries absent; full saved garment document unchanged |
| Original app | Sibling source remains clean; no changes made |

Total: **34 targeted Python tests + 9 UI tests passed**. An older no-fit test initially assumed only area/geometry exclusions; it now also accepts the legitimate fabric-suitability exclusion for denim unsuitable for the light scarf specification. No fit/material rule was weakened. The full unrelated application suite was not rerun for this scoped expansion; previous full overlay baseline was 218 passing tests. No fresh browser/mobile visual acceptance or physical evaluation is claimed.

Each active entry has a saved white-background renderer export in `docs/evidence/catalogue/`. These are exports, **not browser screenshots**. The actual UI renderer is additionally exercised for every active entry.

- [Activated/planned manifest](evidence/catalogue/summary.json)
- [Live API evidence](evidence/catalogue/live-api.json)
- [Placemat rendering](evidence/catalogue/placemat.png)
- [Coaster rendering](evidence/catalogue/coaster.png)

## Files and scope

Knowledge base: `config/product_panels.json`. Activation rules: `app/services/product_library.py`; recommendation filtering in `recommendations.py`. The expansion script is `scripts/expand_product_catalogue.py`. Rebuilding old clothing geometry preserves planned status; rerun the expansion script afterwards to restore full catalogue metadata. UI displays difficulty/supplies and avoids advertising planned garments. PDF wording distinguishes joining allowances from hems. Relevant tests and renderer evidence accompany the change.

No dependencies, model training, model weights, credentials, uploads or unrelated application functionality changed. The review is saved on `ai-v1/hybrid-panels` with tag `ai-v1-catalogue-expansion-review`; this is a software catalogue review, not physical product certification.
