# EcoStitch current scope

Completed and verified on local web: landing/campaign/animations; authentication
and private accounts; local SQLite persistence; photo processing and visible-pixel
panel preview; database-size fabric estimates; compatible product recommendations;
selected product cut panels and tiled A4/Letter PDF; completed-upcycle Green
Meter; marketplace catalogue, stock, COD orders and lifecycle; reporting/admin
review; admin hide and restore to seller draft; dashboard light/dark mode.

Appearance: toggle in the glass account header, per-account browser preference,
system appearance used when no preference exists. Landing palette and printable
canvas/PDF colors are unchanged. Storage failure does not prevent switching.

Deferred: virtual try-on, optional step-by-step stitching instructions, native
compilation/device checks. Native source is updated but uncompiled.

Validation: 90 isolated API regression tests pass; web buyer/seller order flow
and reporting/admin visibility flow verified. Source sizes, fabric availability
and Green Meter weights remain estimates; no semantic seam reconstruction,
verified payments, courier booking or public hosting is claimed.


## Seller orders and sample catalogue

Marketplace now exposes My purchases and My sales separately. My sales displays
an awaiting-confirmation count; opening either view clears old status filters.
Order screens include Refresh orders. Counts refresh when the marketplace opens,
on focus and every 30 seconds while it is visible. GET /marketplace/order-summary
returns only authenticated-account counts, without delivery information.

Three explicitly labelled demo products use real licensed photos and three new
demo seller accounts. They are local order-testing examples, not genuine inventory
or verified thrift provenance. Existing accounts/listings/orders are preserved.
Run `.venv/Scripts/python.exe scripts/seed_demo_marketplace.py --apply` to recreate
missing examples. Re-running skips existing records and preserves stock, seller
edits and moderation. Local login details are in ignored
`docs/runtime/demo-marketplace-accounts.json`; never commit that file.
Photo sources/licenses are in `assets/sample_catalog/CREDITS.md` and listing text.

Latest regression run: 91 tests pass. Browser verified three photo listings with
three sellers, direct sales navigation and stale-filter reset. Seed rerun created
zero duplicates and preserved the existing real order.

# Virtual try-on implementation update

Phase 1 foundation added: authenticated capabilities endpoint, validated person/product image preparation, owner-only image access and deletion, and a 20-preparation per-account limit. Four isolated API tests cover these behaviours. The module does not yet generate images and has no avatar gallery or Studio UI. Model inference, GPU hosting, queue, marketplace selection and tote evaluation remain pending. See [Virtual Try-On SRS](VIRTUAL_TRY_ON_SRS.md) for scope, architecture, phases and acceptance criteria.

Regression validation after this foundation: 95 tests passed, including the four new try-on tests.
