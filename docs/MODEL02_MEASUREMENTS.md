# Model 02B and measurement review

Use the isolated AI worktree and CPU inference environment described in `MODEL01_INTEGRATION.md`. No new dependencies are needed: the existing OpenCV 4.11 installation includes ArUco.

```powershell
.venv/Scripts/python.exe scripts/setup_model02.py "C:/path/to/02 - YOLO11n-Pose - Garment Landmark Detection.zip"
.venv/Scripts/python.exe scripts/verify_model02.py
./Start-AI-V1.ps1
```

The verified Model 02B SHA-256 is `960f86e9d1a31aedeb3144169707f8bf7cb96a8a04aec96b7a83ebcde40d062b`. It predicts 16 padded essential slots across seven raw garment subtypes, mapped to the five segmentation shapes. Trousers use eight essential anchors from the original 14-point annotation. The frozen schema preserves source indices and visibility definitions; model inference confidence is not annotation visibility. Thresholds come from the supplied model card (box 0.25, point 0.5, image size 512). Model/package metrics are historical, not newly reproduced.

## Workflow

Confirm segmentation, then review the numbered landmarks. Green points are model anchors; amber points use a geometric training-median fallback aligned to the confirmed mask. Drag a point or use the coordinate fields under Correct anchors. Measurements recalculate after edits. Place points on visible fabric. Fallback anchors and estimated region boundaries can be poor on rotated, folded, cropped or occluded garments; correct them before confirmation.

- **Quick:** reuses existing standard-size panel dimensions as an approximate image scale. These are size-template estimates, not measurements of the photographed garment.
- **Accurate:** requires the supplied ID 23 ArUco marker, printed at actual size. Measure the black square with a ruler: it must be 5 cm on each side. Place it flat beside the garment, on the same plane, with its white border fully visible. Flatten the garment and photograph from above in good light. Confirm those conditions in the UI. Missing, ambiguous, small, blurred, clipped, overlapping or excessively distorted markers are rejected; choose Quick or Manual, or retake the image.
- **Manual:** enter actual overall flat width and height in centimeters. Those inputs define the image scale; landmark-derived spans, region geometry and areas remain estimates. Values used during software tests are not tape-measured garment ground truth.

Accurate mode applies the marker homography to landmarks and polygon coordinates and integrates its local area scale across visible mask pixels. It corrects planar perspective, not lens distortion or three-dimensional folds. Calibration is an estimate and never labelled physically verified. Flat widths and straight anchor distances are not circumferences or tape measurements along curved seams.

Only visible segmented fabric is counted. Disjoint part masks partition that fabric, including its holes; no back layer or hidden fabric is inferred. Source panels use those visible regions at quantity one, and rectangle fitting excludes segmented holes. Bounds and conservative layout checks do not prove real cutting fit, seam allowance or grain compatibility. Subsequent photo-preview cut controls remain an illustrative existing workflow.

## Persistence and API

GET `/garments/{id}/measurements` reloads current predictions and confirmations. POST `/predict` creates an immutable landmark prediction. POST `/preview` recalculates edits without saving. POST `/confirm` recalculates server-side and persists a separate immutable correction record. All are owner-scoped. Review payloads contain `prediction_id`, `points` (`name`, `x`, `y` in original image pixels), `mode`, optional `manual` (`width_cm`, `height_cm`), `plane_confirmed`, and `expected_confirmation_id` (null initially).

Confirmations retain mode, scale/homography, marker corners and quality checks, class-specific points, dimensions, part polygons, visible area and the exact segmentation revision. Raw model output and original points remain immutable. Regenerating/reconfirming segmentation clears current measurement pointers and downstream caches; old records remain as history. Re-predicting landmarks or confirming new corrections also invalidates derived results. Downstream generation requires both current segmentation and measurement confirmation.

GET `/measurement-marker.svg` downloads an A4 printable marker with instructions. Use the authenticated UI link; print at 100%, with fit-to-page disabled. Always verify its physical dimensions after printing.

Run `.venv/Scripts/python.exe -m unittest discover -s test -v` for the complete suite. `test/test_measurements.py` includes synthetic known-size perspective scenes; these test the algorithm and cannot establish physical camera accuracy. Back up the AI `data/` directory and retain the local model package. The original sibling app remains separate and unchanged.
