# Marketplace progress

| Phase | Scope | Status |
|---|---|---|
| 1 | Listings, search, details, seller collections, draft/edit/archive | Complete on local web |
| 2 | Stock reservation, private COD checkout, orders and status history | Complete on local web; full browser lifecycle verified |
| 3 | Reports, admin access, review decisions, hide/restore and audit history | Complete on local web; hide/restore implemented last |

## Visibility and privacy

Only authenticated completed profiles can use the marketplace. Drafts/archived
listings are owner-only; catalogue filters return published, non-hidden listings.
Images are separately normalized JPEG copies without EXIF, up to four per item.
Private source garments are never published automatically. Accounts cannot access
another user's private projects or delivery addresses. Admin listing review does
not grant access to buyer/seller orders or private garment projects.

Admin IDs are configured server-side in ECOSTITCH_ADMIN_USER_IDS. Default is no
admins. Open reports can be reviewed or dismissed with a note; reports never hide
listings automatically. Published/hidden views are under Manage listings. Hiding
requires an admin, reason and current version. Hidden catalogue photos/details
are unavailable to ordinary buyers. Sellers see the reason, can save edits as a
draft, and cannot clear the hidden flag or republish. Admin restoration returns a
private seller draft. The seller reviews and publishes again. Hide/restore audit
records include actor, action, note and time. Concurrent changes require refresh.

## Orders

Stock reserves atomically; retries are idempotent; exact integer PKR prices,
flat delivery fee and product photo are snapshotted. Delivery details are limited
to buyer/seller. Confirmation, rejection, cancellation, dispatch and delivery are
role/state/version checked. Cancellation returns stock once. Existing orders and
order photos survive listing hiding, archiving or image replacement. COD
collection is seller-reported, with an explicit delivery/collection checkbox.
No online payment or real courier service is integrated.

## Verification

90 regression tests pass, including five new visibility tests. Browser tests in
an isolated database verified buyer checkout (PKR 950.50), seller confirmation,
dispatch/tracking, delivery and COD report, complete order history; reporting,
admin review, hiding and restoration to draft. No live orders/listings were
created or moderated. Dashboard light/dark preference survives reload; mobile
320px layout and header overflow checked. Browser console errors: none recorded.

## Native source and deferred work

Flutter source includes orders, reports, admin review/listing visibility screens
and a saved per-account dashboard appearance toggle. Compilation, analysis and
device verification are deferred; this is not a verified native release.
Virtual try-on and optional stitching instructions remain on hold by user request.
The catalogue is local to this backend; public hosting is not part of this phase.
