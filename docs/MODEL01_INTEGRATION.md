# Model 01 integration

Sprint 1 runs on `ai-v1/sprint-1`. Start the isolated application with `Start-AI-V1.ps1`; API uses 8001 and web uses 8081. The original sibling application uses 8000/8080.

## Installation

Follow `AI_V1_SETUP.md` for the application environment. Keep Torch outside the application environment:

```powershell
py -3.11 -m venv .venv-model01
.venv-model01/Scripts/python.exe -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
.venv-model01/Scripts/python.exe -m pip install -r requirements-model01.txt
.venv/Scripts/python.exe scripts/setup_model01.py "C:/path/to/01 - YOLO11n-Seg - Garment Segmentation.zip"
.venv/Scripts/python.exe scripts/verify_model01.py
```

Use the existing supported Python version if `py -3.11` is unavailable. Resolved inference packages are recorded in `requirements-model01.lock.txt`. Weights are local and excluded from Git. The frozen SHA-256 is `dd6cf45730f6d9070f182b9a91efd8c1ecd9b9b5fb4a0b41df91cc2cd46f40a0`.

## Review workflow

Upload a garment or reopen a saved project. Review the proposed category and mask. Auto, largest YOLO region and rembg foreground strategies are available. Use add/erase brushes on the original-resolution mask, reset unsaved edits if needed, then explicitly confirm. Unsupported categories can be saved as `other`, but automatic panels remain blocked.

Predictions never count as confirmation. Regenerating or changing preprocessing invalidates confirmation and derived results. Category changes and brush edits remain separate from immutable original predictions. Files and SQLite records persist inside this worktree's `data/`. Back up that directory together; generated assets are not committed.

The owned routes are GET `/garments/{id}/segmentation`, POST `/garments/{id}/segmentation/predict`, and POST `/garments/{id}/segmentation/confirm`. Predict accepts `strategy`: `auto`, `yolo_largest`, or `rembg`. Confirm accepts `prediction_id`, `category`, optional `mask_png`, and `expected_confirmation_id`. Use the current confirmation ID (or null initially); stale saves return 409. Masks must match original image dimensions. Existing API clients must implement this confirmation contract before downstream operations.

## Runtime and validation

The application starts a persistent, serialized CPU worker in `.venv-model01`; Torch is not imported into the application environment. Low confidence, ambiguous detections, unsuitable mask area, missing weights or inference errors request review and attempt rembg `u2net`. If fallback also fails, the API reports failure instead of pretending inference succeeded. A first rembg run may require network access to download its public model into `models/rembg`.

Run `.venv/Scripts/python.exe -m unittest discover -s test -v` for regression checks. `verify_model01.py` performs actual local inference and saves visualizations under `artifacts/model01-smoke`; it is not an accuracy benchmark. The supplied model card is historical package evidence. Size-based measurement remains an estimate, and no reference-object calibration was added.
