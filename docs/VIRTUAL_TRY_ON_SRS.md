# EcoStitch Virtual Try-On — scope and implementation plan

Status: Sprint 10 adds optional hosted inference through the official FASHN Space, explicitly requested by the user. Real tops inference passed before integration; free GPU quota subsequently blocked additional category validation. See `SPRINT10_REPORT.md` and `SPRINT10_SETUP.md`. The original owned-worker proposal below remains historical planning, not a deployment claim.

## Goal
Let a signed-in user choose a 2D avatar or upload a person photograph, select a finished product, and generate an image of that person wearing or carrying it. No model training is required for the initial release.

## Model selection
- Clothing: pretrained FASHN VTON v1.5, 972M-parameter pixel-space multimodal diffusion transformer; DWPose provides pose keypoints. Categories: tops, bottoms, one-pieces. Model card reports approximately 8GB inference VRAM and 576×864 output. Apache-2.0 model; retain third-party notices.
- Totes: evaluate pretrained OmniTry unified adapter with FLUX.1-Fill-dev. Official implementation requires at least 28GB VRAM. Its base-model noncommercial terms apply; keep this research feature separate from commercial marketplace deployment.
- Comparison baseline: CatVTON, approximately 899M parameters and 8GB VRAM, CC BY-NC-SA 4.0. It is not the default marketplace engine.
- Pin code and weight revisions after the initial reproducible inference test. Selection remains provisional until tested on EcoStitch examples.

## User workflow
1. Sign in and open Try-on Studio.
2. Choose a licensed/consented adult avatar or upload a person image.
3. Upload a finished product photo; later choose a visible marketplace product directly.
4. Choose tops, bottoms, one-piece or tote. Review inputs and consent to remote processing before sending images to the GPU host.
5. Queue inference; show actual stages (queued, preprocessing, generating, saving), not invented model percentages.
6. Compare input/output, download, save privately or delete.

Cutting panels are not finished product images. A separate future concept renderer would be needed to visualize an unstitched product. Home items such as cushions are outside wearable try-on scope. This is 2D image synthesis, not 3D simulation or a physical fit/size guarantee.

## Architecture
Browser/mobile → authenticated FastAPI API → owner-scoped SQLite job records and private files → provider adapter → our Gradio Hugging Face GPU Space → private result storage.

Keep heavy PyTorch/model dependencies in a separate worker environment, not the existing garment backend. Allow local CUDA worker deployment later through the same provider interface. Never put HF tokens in browser code. Do not use an unrelated public demo as our production backend.

## Phases and acceptance criteria
| Phase | Deliverable | Acceptance |
|---|---|---|
| 1 — preparation | Scope, model capabilities, authenticated input preparation and deletion | Invalid images rejected; another account cannot read/delete inputs; no fake generated result |
| 2 — prove inference | Pinned FASHN worker, interactive experiment notebook, licensed avatar gallery | Real garment outputs with checkpoint, seed, settings and measured runtime |
| 3 — integrate | Studio UI, marketplace selection, persistent queue, provider adapter | Queued job survives reload; errors/timeouts/cancellation handled; consent required before upload to external host |
| 4 — totes | Evaluate OmniTry on tote examples | Proceed only after licensing, GPU compatibility and image-quality checks; unsupported categories clearly blocked |
| 5 — finish | Before/after, downloads, private history, deletion, responsive layout | Owner-only access, bounded uploads/queue, cleanup, meaningful integration tests |

## AI demonstration and evaluation
Show model name/revision, person and product inputs, category, pose keypoints when available, seed, steps, runtime and output. Credit pretrained authors; describe our contribution as preprocessing, orchestration, product routing, evaluation and app integration.

Evaluate a fixed set covering denim jackets, tops, bottoms, dresses, modest outfits and totes. Record product colour/print preservation, person/background preservation, placement, failure rate and runtime. Use human ratings plus suitable reference similarity measures; do not report paired reconstruction accuracy without corresponding ground truth. Test hijab/abaya preservation explicitly rather than assume it.

## Hosting and privacy
Target an owned HF Gradio ZeroGPU Space subject to account eligibility, compatibility, queue and quota. Free GPU hosting is not an always-on availability guarantee. Colab is for interactive notebook experiments, not persistent backend hosting. Do not evade quota limits. Only send the necessary images after explicit remote-processing consent; redact images/tokens from logs and remove temporary worker files. Local originals/results remain owner-scoped and deletable. Explain that processing on HF sends images off the computer.

## Sources checked during planning
- https://github.com/fashn-AI/fashn-vton-1.5
- https://huggingface.co/fashn-ai/fashn-vton-1.5
- https://github.com/Kunbyte-AI/OmniTry
- https://huggingface.co/black-forest-labs/FLUX.1-Fill-dev
- https://huggingface.co/zhengchong/CatVTON
- https://huggingface.co/docs/hub/spaces-zerogpu
- https://research.google.com/colaboratory/faq.html

No HF worker, GPU access, inference quality or generation speed has yet been verified for this project.
