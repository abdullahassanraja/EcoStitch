# Marketplace roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Listings, browsing, product details, seller collections, owner management | Complete for local web; Flutter build pending |
| 2 | Orders, stock/reservations, delivery information, cash on delivery and order status | Implemented; 80 tests pass, final browser and native verification pending |
| 3 | Admin moderation, reporting, seller controls and release verification | Pending |

## Phase 1

- Signed-in users can browse published listings and their product photos.
- Sellers create drafts, publish, edit, archive and restore to draft.
- Title, description, category, exact integer-minor-unit PKR price and up to four
  photos. Publication requires a photo. Categories: Bag, Accessory, Home, Clothing.
- Search title/description, category filters, price sorting and paginated results.
- Product detail gallery and seller collection using public display name only.
- Draft/archived listings and photos are owner-only. Private garment projects,
  source photos, email addresses and Green Meter remain private.
- Product photos are separate canonical JPEG copies with EXIF removed. Supported
  inputs: JPEG, PNG, WebP; 6 MB/photo, 25 MP, four photos per listing. Images are
  capped at 1600 pixels on the long edge. Replacing photos swaps the displayed set.
- Archived pieces leave the catalogue; restoring makes a private draft, allowing
  review before publishing again. No destructive listing-delete endpoint exists.
- Version checks prevent silent overwrite from stale edit windows.
- No fictitious stock, ratings, completed purchases or seller statistics are seeded.
- Ordering/payment controls are intentionally absent until Phase 2.

## API

All routes require an authenticated, completed profile.

- GET/POST `/marketplace/listings`
- GET/PUT `/marketplace/listings/{id}`
- POST `/marketplace/listings/{id}/status` with version and archived/draft
- GET `/marketplace/media/{id}` (published or owner-only visibility)
- GET `/marketplace/sellers/{id}` (public name and published-listing count)

`mine=true` scopes results to the signed-in seller. `status` filters only that
view. Catalogue requests always return published listings. Public seller data
never includes email or other private account fields. Photos are available to
signed-in catalogue viewers, not anonymously on the public landing page.

## Local development

This is a shared catalogue for accounts using the same local backend/database.
It is not an internet-hosted marketplace. Review moderation, hosting/TLS, rate
limits and storage/retention before public release. Image replacement retains old
files privately; automated orphan-file cleanup is a future maintenance task.

Flutter source mirrors Phase 1 and uses authenticated API and image requests.
A Flutter SDK is not installed here; compile, analyze and device verification
remain required before mobile release.

## Verification

Twelve isolated API tests cover drafts/private photos, publication, owner-only
mutations, archive/restore, validation, search, sort, pagination, price precision,
photo normalization, seller privacy, persistence and stale versions.
Browser tests use a separate local server/database with SMTP disabled and test
accounts. They do not create listings in the user's actual catalogue.


Phase 1 verification completed: all 68 regression tests pass. Isolated browser
checks verified draft creation, photo upload, publish, product detail, seller
collection, shopper/owner separation, archive and restore-to-draft. No horizontal
overflow at 320/390/768/1440 px and no browser errors were recorded. The test
catalogue is stored only under ignored runtime files, never in the live database.

## Phase 2

Stock is reserved atomically at checkout. Prices and photos are snapshotted;
retries use an idempotency key. Only buyer and seller see delivery details.
Pending orders can be confirmed/rejected, dispatched and marked delivered by
the seller. Buyer cancellation and seller rejection restore stock once.
COD collection is seller-reported; there is no online payment or courier service.
Twelve additional API tests pass (80 regression tests total). Native compilation
and final end-to-end browser verification remain pending.

## Phase 3 implementation order

1. Listing reports and authenticated admin access.
2. Admin review queue with recorded review decisions.
3. Hide/restore listing controls last. Reports alone never hide listings.

## Reports and review queue (Phase 3, first steps)

Web product details offer Report listing for another seller's published piece.
Reasons: misleading, prohibited content, harassment, other. Optional text is
limited to 1000 characters. One report per user/listing and 20 reports per day.
Reports never change listing visibility.

Admin access is denied by default. Set ECOSTITCH_ADMIN_USER_IDS in the local
.env to comma-separated existing account UUIDs, then restart the API. The local
database operator can obtain IDs from the users table. Never commit real IDs.
No signup, profile or browser request can assign this role. Review reports
appears only for admins; API access checks are independent of button visibility.
Reporter IDs/emails are excluded from the queue. Sellers cannot access reports.

Admins mark an open report reviewed (follow-up needed) or dismissed with a
required note. Reviewer ID/time are stored; version checks prevent clobbering
another review. Closed decisions cannot be overwritten. Hide/restore controls
will be implemented last. Native moderation screens are still pending.

API: POST /marketplace/listings/{id}/reports; GET /marketplace/moderation/access;
GET /marketplace/moderation/reports (status/page); POST
/marketplace/moderation/reports/{id}/review (status/note/version).

Reports/review verification: all 85 API regression tests pass, including five
moderation tests. JavaScript syntax check passes. Browser interaction verification
and native moderation screens remain pending.
