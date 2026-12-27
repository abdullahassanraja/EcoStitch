# Sprint 4 — fabric appearance recognition

Status: PAUSED by user request at the 40% checkpoint on `ai-v1/sprint-4`, following accepted Sprint 3 tag `ai-v1-sprint3-complete` (`aab5d6c`). No Sprint 5 work is authorized or implemented.

## Functionality

The supplied frozen CLIP ViT-B/32 and exported scikit-learn Logistic Regression are used without retraining or estimator reconstruction. All 17 artifact checksums were verified. Classifier SHA-256: `496805216e498a3fbb25a2171f26ae7624189959922db05a16622c4f10f92b2e`; CLIP weights: `a63082132ba4f97a80bea76823f544493bffa8082296d62d71581a4feff1576f`. The exported numeric classes map exactly to cotton, cotton blend (`cotton_mixed`), denim, polyester, silk, viscose and wool.

The persistent offline worker loads components once. Original RGB photos use the exported resize/center crop, bicubic resampling and channel normalization, followed by `vision_model.pooler_output -> visual_projection -> L2 normalization` into 512 float32 features. The exact exported Transformers 4.57.1 and scikit-learn 1.6.1 are installed in the existing isolated inference environment. No pre-existing package/version entry changed, and the app/original environments were not modified.

The review screen displays three ranked fabric scores, supports manual selection of any supported class, explicit uncertain/unknown, regeneration and confirmation. Failed inference supplies manual/unknown selection with no invented scores. Original predictions and human confirmations are separate immutable records. Confirmation is required before downstream progression, including unknown. Changing fabric preserves segmentation, landmarks, measurements, damage and source geometry; only derived product selection is invalidated. Confirmed material metadata is available on the owned garment, recommendations and blueprint data for future consumers, without introducing new fabric-based recommendation rules or stitching modules.

## Actual evidence so far

- Exported RGB normalization, center crop and 224 × 224 processor shape passed numerical synthetic pixel checks.
- Actual repository-shirt inference: cotton blend 0.475148, cotton 0.176336, denim 0.110603. The true composition is unknown; these are not accuracy results.
- Feature output: 512 float32 values; L2 norm 1.000000119. A second prediction reused the same worker and returned identical scores.
- Initial targeted fabric suite: 15 tests passed in 73.068 seconds, covering frozen mapping/configuration, ranking, mandatory review at high scores, manual/unknown selection, missing-model/error fallback, invalid output, stale saves, immutable history, ownership, upstream preservation and downstream metadata.
- Full AI regression, original regression, previous-model compatibility and browser acceptance: pending.

Logs and private evidence remain under ignored `docs/runtime/` and `artifacts/model04-smoke/`.

## Historical results and limits

The supplied held-out report states accuracy 59.90%, top-three accuracy 88.32% and denim F1 91.47%. These are historical package results and were not reproduced here. Classifier scores are uncalibrated appearance rankings, not proof of fiber composition or guaranteed confidence. Whole garments differ from close-up fabric samples; lighting, texture, lining, prints and mixed materials can mislead the closed-set classifier. Cotton/denim labels overlap, and cotton blend is broad. Unknown materials can be forced into a supported class by the model, which is why manual/unknown selection and confirmation always remain available. No new real composition ground truth or held-out classification evaluation was supplied/executed.

## Changed files and FYP evidence

- Package/setup/runtime: `config/model04/*`, `scripts/setup_model04.py`, `model04_worker.py`, `check_model04_preprocessing.py`, `verify_model04.py`, `requirements-model04.txt`, `requirements-model04.lock.txt`, `app/services/model04_client.py`.
- Review and persistence: `app/services/fabric.py`, `fabric_store.py`, `app/routers/fabric.py`; scoped gates in `app/main.py`, and downstream metadata in `recommendations.py` and `product_blueprint.py`.
- Interface: `web/fabric-review.js`, existing pipeline markup, scoped button/layout styles and navigation; dashboard unchanged.
- Validation: `test/test_fabric.py`, relevant pipeline fixtures/gate tests, progress and reports.

FYP evidence: frozen artifact reproducibility, exact exported preprocessing, isolated/lazy model loading, independent modular services, transparent fallback, human decisions and immutable audit history, ownership/revision safeguards, regression evidence and honest distinction between software correctness and model accuracy. No rubric score is claimed.

## Setup and API

Install `requirements-model04.txt` into `.venv-model01` (the isolated inference environment), then run `.venv/Scripts/python.exe scripts/setup_model04.py "path/to/04 - CLIP ViT-B32 - Fabric Recognition.zip"`. Run `scripts/check_model04_preprocessing.py` with the inference Python, and `scripts/verify_model04.py` with the app Python. The combined resolved inference environment is frozen in `requirements-model04.lock.txt`; retain the CPU Torch installation instructions from Model 01. All model loading uses local files with Hugging Face offline mode enabled.

Owned routes: GET `/garments/{id}/fabric`; POST `/predict`; POST `/confirm` with `prediction_id`, `selection` (supported class or `unknown`), `review_acknowledged` and `expected_confirmation_id`. Fabric prediction validity follows the immutable original-photo SHA-256, independent of landmark/damage corrections. No paid services, external inference calls or model downloads are used.

Git reference: paused work-in-progress commit on `ai-v1/sprint-4`; no Sprint 4 acceptance/completion tag.

## Pause and resume state

The user explicitly requested stopping and saving all work. Sprint 4 is not complete. Targeted tests passed, but the complete AI regression, final original regression and previous-model compatibility runs were not complete at pause and must be rerun/collected before acceptance. Partial logs were preserved. Browser verification timed out and remains unexecuted. Verification processes were stopped without touching the original or AI application servers. The current UI/API code is saved as a WIP checkpoint. All weights, private data, credentials and generated evidence remain excluded from Git and persist locally. See PROGRESS.md for exact resume tasks. Do not start Sprint 5.
