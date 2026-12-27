# Sprint 4 — fabric appearance recognition

Status: Sprint 4 software acceptance completed on `ai-v1/sprint-4`, following accepted Sprint 3 tag `ai-v1-sprint3-complete` (`aab5d6c`). Completion tag: `ai-v1-sprint4-complete`. No Sprint 5 work is implemented or authorized.

## Functionality

The supplied frozen CLIP ViT-B/32 and exported scikit-learn Logistic Regression are used without retraining or estimator reconstruction. All 17 artifact checksums were verified. Classifier SHA-256: `496805216e498a3fbb25a2171f26ae7624189959922db05a16622c4f10f92b2e`; CLIP weights: `a63082132ba4f97a80bea76823f544493bffa8082296d62d71581a4feff1576f`. The exported numeric classes map exactly to cotton, cotton blend (`cotton_mixed`), denim, polyester, silk, viscose and wool.

The persistent offline worker loads components once. Original RGB photos use the exported resize/center crop, bicubic resampling and channel normalization, followed by `vision_model.pooler_output -> visual_projection -> L2 normalization` into 512 float32 features. The exact exported Transformers 4.57.1 and scikit-learn 1.6.1 are installed in the existing isolated inference environment. No pre-existing package/version entry changed, and the app/original environments were not modified.

The review screen displays three ranked fabric scores, supports manual selection of any supported class, explicit uncertain/unknown, regeneration and confirmation. Failed inference supplies manual/unknown selection with no invented scores. Original predictions and human confirmations are separate immutable records. Confirmation is required before downstream progression, including unknown. Changing fabric preserves segmentation, landmarks, measurements, damage and source geometry; only derived product selection is invalidated. Confirmed material metadata is available on the owned garment, recommendations and blueprint data for future consumers, without introducing new fabric-based recommendation rules or stitching modules.

## Verified evidence

- Exported RGB normalization, center crop and 224 × 224 processor shape passed numerical synthetic pixel checks.
- Actual repository-shirt inference: cotton blend 0.475148, cotton 0.176336, denim 0.110603. The true composition is unknown; these are not accuracy results.
- Feature output: 512 float32 values; L2 norm 1.000000119. A second prediction reused the same worker and returned identical scores.
- Initial targeted fabric suite: 15 tests passed in 73.068 seconds, covering frozen mapping/configuration, ranking, mandatory review at high scores, manual/unknown selection, missing-model/error fallback, invalid output, stale saves, immutable history, ownership, upstream preservation and downstream metadata.
- Resumed complete AI regression: **176 tests passed in 522.563 seconds**. Resumed original regression: **95 tests passed in 135.410 seconds**. No failed/skipped tests in these final runs. Actual Model 01/02/03 compatibility smokes and browser acceptance passed.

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

Git reference: branch `ai-v1/sprint-4`, completion tag `ai-v1-sprint4-complete`. The tag is verified at publication.

## Checkpoint history

Work was paused at the user's request and saved as `5cbb311`, then explicitly resumed. Interrupted test runs were not counted. Acceptance results below come from the completed resumed runs; no implementation changes beyond the saved checkpoint were needed.

Resumed browser evidence: the real shirt review displayed Cotton blend 47.5%, Cotton 17.6% and Denim 11.1% as model scores with the composition warning. Ranked-card selection, manual Silk selection, regeneration, explicit Unknown confirmation and progression to usable panels worked. The 390x844 layout showed the full image above controls. Actual persisted Unknown confirmation retained original predictions and all prior segmentation/measurement/damage confirmation IDs. These test interactions do not identify the shirt's true fabric.

Resumed verification: original regression passed 95 tests in 135.410 seconds. Actual Model 01 and Model 02 compatibility smoke logs were complete before the pause; the remaining Model 03 smoke was rerun successfully after resume, with 66 clipped suspected-damage pixels on the repository image. The AI app and isolated inference environments report no broken requirements. No pre-existing inference-package version changed. A restricted-tool Python launch failed, but the established authorized execution mode worked; no interpreter or application repair was required.

## Final resumed acceptance evidence

The real-photo browser flow displayed all three model scores, accepted a ranked choice and a supported manual selection, regenerated predictions, saved explicit Unknown, advanced to usable panels and reloaded the same confirmation after server restart. Phone layout was checked at 390 × 844; the complete image appears above controls. No captured browser console errors remained. The original prediction and all prior segmentation, measurement and damage confirmation IDs stayed unchanged. Live recommendation metadata contained `fabric: null`, `status: unknown`, `composition_verified: false`, as intended; no composition certainty was invented.

The restart initially needed startup/prewarm time; verification was retried after the API reported ready. All four original/AI API and web endpoints returned HTTP 200. No application-source fix or dependency replacement was needed after the saved checkpoint. Models, private photos/data, credentials and generated test logs remain local and ignored by Git. The worktree contains only progress/report changes since the WIP checkpoint; implementation is preserved from `5cbb311`.

Sprint 4 software acceptance is complete. Model accuracy limitations remain: the supplied 59.90% accuracy / 88.32% top-three / 91.47% denim F1 are historical package results, not reproduced measurements. No composition ground truth was available. Stop here: Sprint 5 is not implemented or authorized.
