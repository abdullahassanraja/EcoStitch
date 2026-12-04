# EcoStitch editorial hero

Original full-bleed fashion campaign direction inspired by the visual brief at
https://www.evrnu.com/. No reference photography or branding was copied.

Asset: web/assets/ecostitch-editorial-hero-v1.webp (126 KB).
Generated with the built-in image generation tool; optimized to WebP for delivery.
The generated original remains in the Codex generated_images directory.

Generation prompt:
Generate a photorealistic premium sustainable-fashion campaign photograph for an EcoStitch website hero, landscape 16:9. An adult female South Asian fashion model with dark slicked-back hair, natural realistic face, confident editorial expression, wearing an exquisitely constructed oversized ivory recycled-cotton jacket with visible patchwork seams and wide-leg washed charcoal denim trousers. Three-quarter body portrait, model positioned in the RIGHT half of frame, turned slightly toward camera, asymmetric relaxed sculptural pose, fabric moving subtly in wind. Expansive warm gray concrete architectural backdrop with a soft olive-gray shadow and understated sunlit texture. LEFT HALF mostly empty darker muted olive-gray concrete for white website headline overlay. Warm side sunlight, nuanced shadows, restrained high fashion art direction, tactile cotton weave and seam detail, realistic skin pores, film grain, 85mm editorial photography, elegant slightly desaturated color grade. Full bleed image, no typography, no logos, no watermark, no graphics, no collage. Scene should feel striking and minimal, like a luxury circular fashion magazine campaign.

Responsive layout verified visually at desktop and 390 px, with overflow checks
also passing at 320 px. Public hero preview used an isolated static copy without
signing out or changing the user's account. Existing data-auth hooks are retained.

Report styling in the same update includes accessible reason radio cards, a
character counter, submission feedback, review cards, review notes and an empty
state. The live admin review empty state was inspected visually. No real reports
or moderation decisions were created during these checks.

## Complete landing redesign

Extended the campaign direction into a lime marquee, dark impact section,
interactive process studio, marketplace editorial feature, closing statement and
footer. Public process tabs support click, arrow keys, Home/End and ARIA tab
selection. Illustrations are explicitly an example walkthrough. Marquee animation
respects prefers-reduced-motion. Existing registration/sign-in hooks are retained.

Browser verification: desktop impact/process/closing sections inspected visually;
390 px mobile process inspected visually; 390/320 px page and section overflow
checks pass. Preview tabs switch the displayed visual and title correctly.
No browser errors recorded. JavaScript syntax and git diff checks pass.

## Value-formula copy

Dream outcome: make a new favourite from clothes already owned, and keep fabric
in use. Perceived likelihood: explain the photo/type/size-to-ideas-to-PDF flow,
with clear answers about fabric estimates and sewing requirements. Time/effort:
make the first step concrete (one garment/photo), and replace vague navigation
with personal action labels. No guaranteed outcomes, unsupported time savings,
financial savings, or emissions claims were introduced. Existing cited waste
statistics are unchanged. FAQ explains how estimated Green Meter weight works.

Hero: New favourites. Less waste. Made by you.
Primary CTA: Find my next project.
Final CTA: Give my garment a second life.

Visual check: desktop hero, mobile FAQ, 390/320 px overflow checks; contribution
FAQ expanded successfully. JavaScript syntax and git diff checks pass.

## Glass header and encouraging Green Meter

Landing navigation uses a centered frosted-glass capsule with a black-filtered
transparent logo and dark sign-in button. Desktop and 390px mobile appearance
verified; no overflow. At a displayed 0.00 kg, the web card shows Start greener.
and an invitation to complete a first upcycle. Positive totals retain kilogram
values and normal impact labels. Both states were checked against the actual
refreshGreen renderer. Flutter source receives the same invitation; native
compilation remains pending. Recorded weights and Green Meter calculations are
unchanged.

## Motion and matching dashboard header

Added progressive IntersectionObserver reveals (one-time, staggered), hero entry
and image settling, native smooth anchor navigation, animated conic edge tracing
on glass headers and the process workbench, a slow studio scan and button hover
feedback. Scrolling is native; no wheel/touch interception. Reduced-motion CSS
and preference-change handling disable decorative movement and show all content.
No-JavaScript content remains visible. Dashboard account controls now share a
centered glass capsule with the landing header.

Browser checks confirmed anchor navigation, visible revealed process content,
edge animation registration, no landing overflow and mobile account header
appearance. Account-name contrast was corrected after inspection. Light/dark
dashboard theme is a separate next step and has not been implemented.
