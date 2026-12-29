# Sprint 10 — hosted Virtual Try-On

Implemented an independent, consent-based FASHN Try-on Studio. Real inference succeeded before integration. The app is available at **http://127.0.0.1:8081/**; its API uses port 8001. Free hosted GPU quota was later exhausted during extra category validation. No paid service, local FASHN weights, retraining or quota workaround was used.

## Delivered functionality

The previous implementation had authenticated private-input preparation APIs and a planning document, but no connected generation UI. Those APIs and existing image validation were reused. A new account-bar **Try-on** entry opens an EcoStitch welcome screen, followed by the independent studio.

The approved visual extension adds an original male-model campaign image, **Let’s try** navigation, two equal dotted drag-and-drop/upload windows, local image previews, owned-garment selection, mobile stacking and a lime **Do the magic ✨** action. While a real job is pending, **Doing magic for you…** and rotating reviewed care/reuse tips appear alongside its actual queued/processing/error status. Tips contain no invented statistics or model progress. The campaign image is decorative and never used as a live result or default uploaded person.

Users can upload a person and garment, or select an owned garment, choose tops/bottoms/one-pieces and flat-lay/model photo type, explicitly consent to external processing, generate, compare before/after, save privately, download and delete preparations with their previews. Consent resets when inputs change. Opening the welcome or changing inputs does not submit inference. Previous results clear before a new submission and never stand in for a failed generation.

Owner-only SQLite jobs and private images persist across reload/restart. Optional project association verifies ownership without requiring or changing segmentation, measurements, panels, cutting or any other upcycling stage. A single bounded background worker keeps FastAPI responsive. Requests have a 180-second hosted inference deadline, a 240-second parent bound, one pending job per owner and three globally. There are no automatic inference resubmissions. Interrupted jobs become failed rather than falsely completed; results are not silently regenerated.

## Actual hosted tests

Official Space: https://huggingface.co/spaces/fashn-ai/fashn-vton-1.5. Tested source revision: `a5c2a51f8f982b641a339cf228999de01db0dcaa`; endpoint `/try_on`; isolated client `gradio_client==2.7.2`.

Configuration: **20 sampling steps, guidance 1.5, seed 42, segmentation-free true**. The official remote implementation fixes **one output**. The host controls future code and model revisions; this is a tested contract, not an immutable hosted deployment.

| Test | Actual result |
|---|---|
| Standalone Gradio, official paired example 3, tops/flat-lay | Successful; 41.688 s end to end |
| FastAPI integration, same official demo pair | Successful; 24.965 s worker time |
| FastAPI submission | Returned in 0.177 s |
| Full API test including polling/save/download | 25.814 s |
| Observed real states | queued → processing → completed |
| Concurrent API checks during generation | 0.043–0.073 s, eight checks |
| Saved result after API restart | Still completed/saved; image byte hash identical |
| Extra official bottoms example 5 | Failed with GPU quota error after 15.716 s; no result |
| One-pieces actual inference | Not attempted after quota exhaustion |

The two automated successful outputs are 576×823. The navy top's general appearance transfers, but embroidery/smocking detail softens and some person/background features are repainted. These are qualitative observations, not fit, identity, texture-fidelity or accuracy metrics. Host load/warmness is uncontrolled, so timings are not pure GPU compute benchmarks. A separate user-run completed/saved preview reporting 44.602 s was observed in the browser; its photos are not published.

Public samples: [direct Gradio result](evidence/sprint10/standalone-demo-top.webp), [FastAPI result](evidence/sprint10/official-demo-top.jpg). Inputs came from the official Space's paired demo assets at the tested revision. Automation did not send private user photographs. No precomputed example was presented as a fresh generation.

## Verification

| Check | Result |
|---|---|
| Complete final AI Python regression | **259 passed**, in disjoint partitions: 121 / 377.538 s and 138 / 344.040 s |
| Unmodified original application suite | **95 passed / 156.001 s** |
| Final UI/render/interaction suite | **22 passed** |
| Relevant backend coverage | Consent, ownership/project isolation, validation, queue bounds, quota, timeout/cancellation, parent deadline, invalid/path-escaping results, save/download, deletion and restart persistence |
| UI coverage | Welcome navigation, local drop previews, invalid drops, consent reset, real-state waiting tips, project-image URL normalization, safe rendering and existing pipeline UI regressions |
| Browser | Desktop 1280×720 and iPhone SE emulation 375×667; physical phone not tested |

An initial full run executed 259 tests with one failure: a new invariance test compared the POST upload presentation with a differently serialized GET document. It now compares GET before versus GET after try-on creation and passes, proving no project mutation. Investigation also corrected the new studio's handling of relative stored image paths. The complete final rerun passed all 259 tests. Final visual work was confined to frontend/assets after functional verification, followed by the expanded 22-test UI suite.

Browser checks confirmed completed before/after rendering, persistence after refresh, readable black/white controls, desktop columns and mobile stacking. Heading contrast and welcome overflow were corrected. Native image-picker automation temporarily lost accessibility capture; the user completed their own selection/generation, after which inspection recovered. Private photo-bearing screenshots are retained only under `E:\EcoStitch-local\sprint10`. Privacy-safe forms and the decorative welcome are in [evidence](evidence/sprint10/).

## Storage, privacy and preservation

The hosted client environment, downloads, temporary files and new input/result images are on E:. Small metadata remains in the existing AI SQLite database. Legacy preparations are still readable. Provider download caches are removed after importing a validated, metadata-stripped JPEG; private image responses use `no-store`. Optional `ECOSTITCH_HF_TOKEN` stays in the server environment and is never serialized to the browser. The UI names the external Space and warns that its processing/retention policies apply; local deletion does not promise external deletion.

Original application source and Python environment remain unchanged. The AI app's existing environment also received no new dependencies: the Gradio client runs separately. No core model or upcycling service was modified. No later sprint was started.

Main changes: `app/services/try_on.py`, new `try_on_jobs.py`, `app/routers/try_on.py`, `scripts/try_on_worker.py`, `config/try_on.json`, `requirements-try-on.txt`, `web/try-on.js`, `web/try-on.css`, scoped additions to `web/index.html`, relevant tests, setup/report/evidence and progress documentation.

## Limitations and recommendations

The current external blocker is free GPU quota. Wait for provider renewal before more live tests; no further hosted calls were made after the quota failure. Bottoms image quality remains unverified, and one-pieces was not attempted. Category validation/routing is implemented, but those facts do not establish visual quality across all categories. The public Space is a research/demo dependency, not an always-on production guarantee.

Preview images can alter bodies, identity, pose, occlusion, prints and details. They do not establish physical size, sewing feasibility or real fit. The queue targets the current single API process, not distributed deployment. Waiting-tip rotation is tested automatically; no extra GPU call was spent solely to photograph the redesigned waiting card.

Setup: [SPRINT10_SETUP.md](SPRINT10_SETUP.md). Structured timings and limitations: [evaluation.json](evidence/sprint10/evaluation.json). Decorative asset: `web/assets/tryon-male-hero.webp`; built-in image generation was used without a new paid API setup. Its original prompt and provenance are recorded in [welcome-asset.md](evidence/sprint10/welcome-asset.md).

Git branch: `ai-v1/hybrid-panels`. Review tag: `ai-v1-sprint10-review`. Publication references are recorded in `PROGRESS.md`. Stop after Sprint 10.
