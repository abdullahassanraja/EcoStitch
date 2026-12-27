# EcoStitch source API reference

**Development-stage static inspection only. Testing and validation: Planned  -  To Be Completed During the Testing Phase.** Twelve registered application operations are present (two GET, ten POST). No application import, request or execution was performed for this update. Source files: `app/main.py`, included `app/routers/garments.py`, Pydantic request/response classes and service implementations.

## Common contract and limitations

Authentication and authorization: **none enforced in the current FastAPI handlers**, including UUID/database routes. There is no required JWT or owner/role dependency. Supabase anonymous client sign-in is a separate layer and does not authenticate backend callers. This is a code security gap, not a claim that the routes are safely public or currently deployed.

JSON POSTs use `Content-Type: application/json`; path IDs are strings, with UUID validation explicitly applied only by the UUID preprocess handler. No query parameters or additional mandatory headers are declared. Optional fields are nullable only where the schema says so; extra fields are ignored by Pydantic defaults. Garment types/sizes are unconstrained strings, so unsupported strings can fall back to default geometry instead of rejection. Base64 bodies and panel dictionaries lack strong size/shape constraints.

All examples below are **illustrative source-aligned examples**, not executed requests/responses in this audit or operational evidence. Base64 placeholders are not valid image payloads and must not be submitted as working samples. Panel values mirror inspected constant templates; a historical sample was used as a transcription aid, without re-running it. URL/path/ID examples are synthetic. Binary PDF responses do not have a JSON success schema.

Schema provenance: `openapi.yaml` was generated during the earlier audit and is now reviewed statically. It retains actual declared models and incomplete root-alias schemas, with source-corrected binary PDF media. Stale docstrings about AI and coin detection are not implementation proof. No new OpenAPI generation/import occurred.

Typical framework errors: validation 422 with `detail` array, method 405 and missing route 404. Explicit HTTPException errors use `{"detail":"message"}`; unhandled exceptions may yield plain-text 500. No 401/403 enforcement currently exists. Individual source-specific errors are described below.

## Registered operations

### POST `/garments/{garment_id}/preprocess`

Purpose: Retrieve garment by UUID, download image, preprocess, detect coin separately, upload cutout and update status. Standard-size selection remains the SRS measurement design..

Code status: **Implemented in Code - Not Tested**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: `garment_id` (path, required string). Query parameters: none.

Request body: none.

Illustrative HTTP 200 response:

```json
{
  "garment_id": "00000000-0000-4000-8000-000000000001",
  "status": "preprocessed",
  "reference_object_detected": false,
  "reference_object_pixel_diameter": null,
  "cutout_image_url": "synthetic-user/00000000-0000-4000-8000-000000000001_cutout.png"
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 404 invalid UUID or missing garment; 400 garment lacks image_url; 500 database retrieval/download/background-removal/upload failures. Some status-write failures are caught.

Declared OpenAPI response codes: 200, 404, 400, 500, 422. Runtime behavior remains unverified.

### POST `/garments/preprocess-image`

Purpose: Decode base64, process cutout and optionally enqueue storage upload. Coin fields always false/null; no garments row insert/status update here..

Code status: **Implemented in Code - Not Tested**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `image_data` | string | yes | `no default` | DataURL or base64 encoded image string |
| `garment_id` | string / null | no | `no default` | Optional associated garment identifier |

Illustrative request body:

```json
{
  "image_data": "data:image/png;base64,<valid-image-base64>"
}
```

Illustrative HTTP 200 response:

```json
{
  "status": "preprocessed",
  "garment_id": null,
  "reference_object_detected": false,
  "reference_object_pixel_diameter": null,
  "cutout_data_url": "data:image/png;base64,<processed-PNG-base64>",
  "cutout_storage_path": null
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 missing image_data; 400 base64 decode error; 500 processing exception. Decoder is permissive, so malformed text does not universally map to 400. Background storage failure may not change the returned response.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/garments/generate-panels`

Purpose: Fixed source-panel templates; does not resolve database template/chart formulas or target nesting. Valid UUID may trigger garments lookup/write, with errors swallowed..

Code status: **Partially Implemented**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `garment_id` | string / null | no | `no default` | UUID of the garment record |
| `garment_type` | string / null | no | `"t_shirt"` | Garment type override |
| `size_label` | string / null | no | `"M"` | Size label override (S, M, L, XL) |

Illustrative request body:

```json
{}
```

Illustrative HTTP 200 response:

```json
{
  "status": "success",
  "garment_id": "direct_session",
  "garment_type": "t_shirt",
  "size_label": "M",
  "computed_panels": [
    {
      "id": "C1",
      "name": "Ribbed Neckband",
      "shape": "rectangle",
      "dimensions_cm": {
        "width": 42.0,
        "height": 3.5
      },
      "dimensions_in": {
        "width": 16.5,
        "height": 1.4
      },
      "normalized_rect": {
        "x": 0.16,
        "y": 0.05,
        "w": 0.68,
        "h": 0.07
      },
      "color": "#B98A3E",
      "notes": "Cut 1 cross-grain ribbing"
    },
    {
      "id": "A1",
      "name": "Front Bodice",
      "shape": "curved_neckline",
      "dimensions_cm": {
        "width": 52.0,
        "height": 70.0,
        "top_width": 44.2,
        "bottom_width": 52.0
      },
      "dimensions_in": {
        "width": 20.5,
        "height": 27.6,
        "top_width": 17.4,
        "bottom_width": 20.5
      },
      "normalized_rect": {
        "x": 0.06,
        "y": 0.16,
        "w": 0.42,
        "h": 0.52
      },
      "color": "#234430",
      "notes": "Cut 1 with curved scoop neckline"
    },
    {
      "id": "A2",
      "name": "Back Bodice",
      "shape": "rectangle",
      "dimensions_cm": {
        "width": 52.0,
        "height": 72.0
      },
      "dimensions_in": {
        "width": 20.5,
        "height": 28.3
      },
      "normalized_rect": {
        "x": 0.52,
        "y": 0.16,
        "w": 0.42,
        "h": 0.52
      },
      "color": "#B98A3E",
      "notes": "Cut 1 straight neckline"
    },
    {
      "id": "B1",
      "name": "Left Sleeve",
      "shape": "trapezoid",
      "dimensions_cm": {
        "width": 24.0,
        "height": 22.0,
        "top_width": 24.0,
        "bottom_width": 18.0
      },
      "dimensions_in": {
        "width": 9.4,
        "height": 8.7,
        "top_width": 9.4,
        "bottom_width": 7.1
      },
      "normalized_rect": {
        "x": 0.08,
        "y": 0.72,
        "w": 0.4,
        "h": 0.23
      },
      "color": "#3B7A57",
      "notes": "Cut 1 left sleeve"
    },
    {
      "id": "B2",
      "name": "Right Sleeve",
      "shape": "trapezoid",
      "dimensions_cm": {
        "width": 24.0,
        "height": 22.0,
        "top_width": 24.0,
        "bottom_width": 18.0
      },
      "dimensions_in": {
        "width": 9.4,
        "height": 8.7,
        "top_width": 9.4,
        "bottom_width": 7.1
      },
      "normalized_rect": {
        "x": 0.52,
        "y": 0.72,
        "w": 0.4,
        "h": 0.23
      },
      "color": "#3B7A57",
      "notes": "Cut 1 mirrored right sleeve"
    }
  ]
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 body validation; UUID lookup/write failures are caught and can still return a local success. No documented enum error; unexpected service failure can be 500.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/garments/{garment_id}/generate-panels`

Purpose: Fixed source-panel templates; does not resolve database template/chart formulas or target nesting. Valid UUID may trigger garments lookup/write, with errors swallowed..

Code status: **Partially Implemented**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: `garment_id` (path, required string). Query parameters: none.

Request body: none.

Illustrative HTTP 200 response:

```json
{
  "status": "success",
  "garment_id": "00000000-0000-4000-8000-000000000001",
  "garment_type": "t_shirt",
  "size_label": "M",
  "computed_panels": [
    {
      "id": "C1",
      "name": "Ribbed Neckband",
      "shape": "rectangle",
      "dimensions_cm": {
        "width": 42.0,
        "height": 3.5
      },
      "dimensions_in": {
        "width": 16.5,
        "height": 1.4
      },
      "normalized_rect": {
        "x": 0.16,
        "y": 0.05,
        "w": 0.68,
        "h": 0.07
      },
      "color": "#B98A3E",
      "notes": "Cut 1 cross-grain ribbing"
    },
    {
      "id": "A1",
      "name": "Front Bodice",
      "shape": "curved_neckline",
      "dimensions_cm": {
        "width": 52.0,
        "height": 70.0,
        "top_width": 44.2,
        "bottom_width": 52.0
      },
      "dimensions_in": {
        "width": 20.5,
        "height": 27.6,
        "top_width": 17.4,
        "bottom_width": 20.5
      },
      "normalized_rect": {
        "x": 0.06,
        "y": 0.16,
        "w": 0.42,
        "h": 0.52
      },
      "color": "#234430",
      "notes": "Cut 1 with curved scoop neckline"
    },
    {
      "id": "A2",
      "name": "Back Bodice",
      "shape": "rectangle",
      "dimensions_cm": {
        "width": 52.0,
        "height": 72.0
      },
      "dimensions_in": {
        "width": 20.5,
        "height": 28.3
      },
      "normalized_rect": {
        "x": 0.52,
        "y": 0.16,
        "w": 0.42,
        "h": 0.52
      },
      "color": "#B98A3E",
      "notes": "Cut 1 straight neckline"
    },
    {
      "id": "B1",
      "name": "Left Sleeve",
      "shape": "trapezoid",
      "dimensions_cm": {
        "width": 24.0,
        "height": 22.0,
        "top_width": 24.0,
        "bottom_width": 18.0
      },
      "dimensions_in": {
        "width": 9.4,
        "height": 8.7,
        "top_width": 9.4,
        "bottom_width": 7.1
      },
      "normalized_rect": {
        "x": 0.08,
        "y": 0.72,
        "w": 0.4,
        "h": 0.23
      },
      "color": "#3B7A57",
      "notes": "Cut 1 left sleeve"
    },
    {
      "id": "B2",
      "name": "Right Sleeve",
      "shape": "trapezoid",
      "dimensions_cm": {
        "width": 24.0,
        "height": 22.0,
        "top_width": 24.0,
        "bottom_width": 18.0
      },
      "dimensions_in": {
        "width": 9.4,
        "height": 8.7,
        "top_width": 9.4,
        "bottom_width": 7.1
      },
      "normalized_rect": {
        "x": 0.52,
        "y": 0.72,
        "w": 0.4,
        "h": 0.23
      },
      "color": "#3B7A57",
      "notes": "Cut 1 mirrored right sleeve"
    }
  ]
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 body validation; UUID lookup/write failures are caught and can still return a local success. No documented enum error; unexpected service failure can be 500.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/garments/generate-ai-mockup`

Purpose: Pillow composition through provider factory; no integrated Gemini image result. UUID branch supports cache/storage/logging; direct branch bypasses pair logging..

Code status: **Partially Implemented**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `garment_id` | string / null | no | `no default` | UUID of the garment record |
| `image_data` | string / null | no | `no default` | Direct base64 DataURL of garment cutout |
| `garment_type` | string / null | no | `"t_shirt"` | Garment type override |
| `size_label` | string / null | no | `"M"` | Size label override (S, M, L, XL) |

Illustrative request body:

```json
{}
```

Illustrative HTTP 200 response:

```json
{
  "status": "unavailable",
  "garment_id": "",
  "mockup_url": null,
  "mockup_data_url": null,
  "overlay_url": null,
  "cached": false,
  "message": "No direct image provided and garment_id is not a valid UUID"
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 body validation; most missing image/ID/record/provider/storage failures return HTTP 200 with status unavailable and message. Final overlay signing/unhandled failures can still be 500. No explicit bounded provider timeout is coded.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/garments/{garment_id}/generate-ai-mockup`

Purpose: Pillow composition through provider factory; no integrated Gemini image result. UUID branch supports cache/storage/logging; direct branch bypasses pair logging..

Code status: **Partially Implemented**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: `garment_id` (path, required string). Query parameters: none.

Request body: none.

Illustrative HTTP 200 response:

```json
{
  "status": "unavailable",
  "garment_id": "00000000-0000-4000-8000-000000000001",
  "mockup_url": null,
  "mockup_data_url": null,
  "overlay_url": null,
  "cached": false,
  "message": "Garment record not found in database"
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 body validation; most missing image/ID/record/provider/storage failures return HTTP 200 with status unavailable and message. Final overlay signing/unhandled failures can still be 500. No explicit bounded provider timeout is coded.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/garments/export-pdf`

Purpose: Generate PDF attachment using supplied panels or source templates. This documents export code only; target-layout integration is pending..

Code status: **Implemented in Code - Not Tested**. Authentication/authorization: none enforced. Source: `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `garment_id` | string / null | no | `"GMT-CUSTOM"` | Garment record identifier |
| `garment_type` | string / null | no | `"t_shirt"` | Garment type (t_shirt, pants, dress) |
| `size_label` | string / null | no | `"M"` | Size label (S, M, L, XL) |
| `panels` | array[object] / null | no | `no default` | Computed panels list |
| `cad_diagram_data_url` | string / null | no | `no default` | Base64 DataURL of CAD panels diagram |
| `mockup_data_url` | string / null | no | `no default` | Base64 DataURL of AI mockup |

Illustrative request body:

```json
{}
```

Source-defined success: HTTP 200, `application/pdf` binary bytes; `Content-Disposition: attachment; filename="EcoStitch_Pattern_GMT-CUSTOM.pdf"` for the default request. No JSON success response.

Status/error behavior (source-inferred): 422 body validation; PDF assembly failure raises 500 with detail beginning Failed to build PDF tech-pack. Invalid embedded base64 may be logged/ignored; invalid image content can fail during assembly.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/generate-panels`

Purpose: Fixed source-panel templates; does not resolve database template/chart formulas or target nesting. Valid UUID may trigger garments lookup/write, with errors swallowed..

Code status: **Partially Implemented**. Authentication/authorization: none enforced. Source: `app/main.py` delegating to `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `garment_id` | string / null | no | `no default` | UUID of the garment record |
| `garment_type` | string / null | no | `"t_shirt"` | Garment type override |
| `size_label` | string / null | no | `"M"` | Size label override (S, M, L, XL) |

Illustrative request body:

```json
{}
```

Illustrative HTTP 200 response:

```json
{
  "status": "success",
  "garment_id": "direct_session",
  "garment_type": "t_shirt",
  "size_label": "M",
  "computed_panels": [
    {
      "id": "C1",
      "name": "Ribbed Neckband",
      "shape": "rectangle",
      "dimensions_cm": {
        "width": 42.0,
        "height": 3.5
      },
      "dimensions_in": {
        "width": 16.5,
        "height": 1.4
      },
      "normalized_rect": {
        "x": 0.16,
        "y": 0.05,
        "w": 0.68,
        "h": 0.07
      },
      "color": "#B98A3E",
      "notes": "Cut 1 cross-grain ribbing"
    },
    {
      "id": "A1",
      "name": "Front Bodice",
      "shape": "curved_neckline",
      "dimensions_cm": {
        "width": 52.0,
        "height": 70.0,
        "top_width": 44.2,
        "bottom_width": 52.0
      },
      "dimensions_in": {
        "width": 20.5,
        "height": 27.6,
        "top_width": 17.4,
        "bottom_width": 20.5
      },
      "normalized_rect": {
        "x": 0.06,
        "y": 0.16,
        "w": 0.42,
        "h": 0.52
      },
      "color": "#234430",
      "notes": "Cut 1 with curved scoop neckline"
    },
    {
      "id": "A2",
      "name": "Back Bodice",
      "shape": "rectangle",
      "dimensions_cm": {
        "width": 52.0,
        "height": 72.0
      },
      "dimensions_in": {
        "width": 20.5,
        "height": 28.3
      },
      "normalized_rect": {
        "x": 0.52,
        "y": 0.16,
        "w": 0.42,
        "h": 0.52
      },
      "color": "#B98A3E",
      "notes": "Cut 1 straight neckline"
    },
    {
      "id": "B1",
      "name": "Left Sleeve",
      "shape": "trapezoid",
      "dimensions_cm": {
        "width": 24.0,
        "height": 22.0,
        "top_width": 24.0,
        "bottom_width": 18.0
      },
      "dimensions_in": {
        "width": 9.4,
        "height": 8.7,
        "top_width": 9.4,
        "bottom_width": 7.1
      },
      "normalized_rect": {
        "x": 0.08,
        "y": 0.72,
        "w": 0.4,
        "h": 0.23
      },
      "color": "#3B7A57",
      "notes": "Cut 1 left sleeve"
    },
    {
      "id": "B2",
      "name": "Right Sleeve",
      "shape": "trapezoid",
      "dimensions_cm": {
        "width": 24.0,
        "height": 22.0,
        "top_width": 24.0,
        "bottom_width": 18.0
      },
      "dimensions_in": {
        "width": 9.4,
        "height": 8.7,
        "top_width": 9.4,
        "bottom_width": 7.1
      },
      "normalized_rect": {
        "x": 0.52,
        "y": 0.72,
        "w": 0.4,
        "h": 0.23
      },
      "color": "#3B7A57",
      "notes": "Cut 1 mirrored right sleeve"
    }
  ]
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 body validation; UUID lookup/write failures are caught and can still return a local success. No documented enum error; unexpected service failure can be 500.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/generate-ai-mockup`

Purpose: Pillow composition through provider factory; no integrated Gemini image result. UUID branch supports cache/storage/logging; direct branch bypasses pair logging..

Code status: **Partially Implemented**. Authentication/authorization: none enforced. Source: `app/main.py` delegating to `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `garment_id` | string / null | no | `no default` | UUID of the garment record |
| `image_data` | string / null | no | `no default` | Direct base64 DataURL of garment cutout |
| `garment_type` | string / null | no | `"t_shirt"` | Garment type override |
| `size_label` | string / null | no | `"M"` | Size label override (S, M, L, XL) |

Illustrative request body:

```json
{}
```

Illustrative HTTP 200 response:

```json
{
  "status": "unavailable",
  "garment_id": "",
  "mockup_url": null,
  "mockup_data_url": null,
  "overlay_url": null,
  "cached": false,
  "message": "No direct image provided and garment_id is not a valid UUID"
}
```

Source return branch illustration only; UUID examples require a matching synthetic database fixture or represent the missing-record branch.

Status/error behavior (source-inferred): 422 body validation; most missing image/ID/record/provider/storage failures return HTTP 200 with status unavailable and message. Final overlay signing/unhandled failures can still be 500. No explicit bounded provider timeout is coded.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### POST `/export-pdf`

Purpose: Generate PDF attachment using supplied panels or source templates. This documents export code only; target-layout integration is pending..

Code status: **Implemented in Code - Not Tested**. Authentication/authorization: none enforced. Source: `app/main.py` delegating to `app/routers/garments.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

JSON object body required:

| Field | Type | Required | Default | Meaning / validation |
|---|---|---|---|---|
| `garment_id` | string / null | no | `"GMT-CUSTOM"` | Garment record identifier |
| `garment_type` | string / null | no | `"t_shirt"` | Garment type (t_shirt, pants, dress) |
| `size_label` | string / null | no | `"M"` | Size label (S, M, L, XL) |
| `panels` | array[object] / null | no | `no default` | Computed panels list |
| `cad_diagram_data_url` | string / null | no | `no default` | Base64 DataURL of CAD panels diagram |
| `mockup_data_url` | string / null | no | `no default` | Base64 DataURL of AI mockup |

Illustrative request body:

```json
{}
```

Source-defined success: HTTP 200, `application/pdf` binary bytes; `Content-Disposition: attachment; filename="EcoStitch_Pattern_GMT-CUSTOM.pdf"` for the default request. No JSON success response.

Status/error behavior (source-inferred): 422 body validation; PDF assembly failure raises 500 with detail beginning Failed to build PDF tech-pack. Invalid embedded base64 may be logged/ignored; invalid image content can fail during assembly.

Declared OpenAPI response codes: 200, 422. Runtime behavior remains unverified.

### GET `/`

Purpose: Static service metadata.

Code status: **Implemented in Code - Not Tested**. Authentication/authorization: none enforced. Source: `app/main.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

Request body: none.

Illustrative HTTP 200 response:

```json
{
  "service": "EcoStitch Preprocessing API",
  "version": "1.0.0",
  "status": "online",
  "docs": "/docs"
}
```



Status/error behavior (source-inferred): No explicit custom error codes; configuration/import/runtime exceptions remain possible.

Declared OpenAPI response codes: 200. Runtime behavior remains unverified.

### GET `/health`

Purpose: Configuration/liveness indicator; does not check live database/model readiness.

Code status: **Implemented in Code - Not Tested**. Authentication/authorization: none enforced. Source: `app/main.py`; related service sources described above and in the module matrix.

Parameters: none. Query parameters: none.

Request body: none.

Illustrative HTTP 200 response:

```json
{
  "status": "healthy",
  "supabase_configured": false,
  "supabase_url": "http://127.0.0.1:9"
}
```

The health example uses a synthetic local configuration; healthy is a source return value, not this audit’s health finding.

Status/error behavior (source-inferred): No explicit custom error codes; configuration/import/runtime exceptions remain possible.

Declared OpenAPI response codes: 200. Runtime behavior remains unverified.


## Source-inferred image-success and error shapes

For a direct image mockup, the source can return status ready, synthetic garment_id direct_session, mockup_data_url containing base64 PNG, cached false and nullable remaining response fields. The returned image is a deterministic Pillow render even when Gemini is configured. UUID mockup can instead return signed mockup_url/overlay_url and cached true/false. No real signed URL or image payload is included.

Illustrative validation failure: `{"detail":[{"type":"missing","loc":["body","image_data"],"msg":"Field required","input":{}}]}`. Illustrative UUID-preprocess rejection: `{"detail":"Garment 'not-a-uuid' was not found in the database (invalid UUID)."}`. These are code/schema illustrations, not new execution results.

## Planned service categories from SRS Table 5.2

Recommendation (M4), nesting/fit (M10), marketplace (M8), COD orders (M14), Green Meter (M7), analytics (M15) and dataset export/retention (M13) are specified but lack registered APIs. Account/admin/avatar/workflow services are also incomplete. The SRS supplies no exact planned routes or schemas; none are invented here.

## Framework documentation utilities

FastAPI configuration exposes GET `/openapi.json`, `/docs`, `/docs/oauth2-redirect` and `/redoc` separately from the 12 application operations. Source metadata and documentation need no authentication. Availability in a running deployment is not established by this audit.

## Declared model dictionary

These are source-generated schema definitions preserved from the earlier contract. They establish field contracts, not test evidence; root alias 200 schemas remain incomplete. Optional/null fields and required lists should be read literally.

### DirectPreprocessRequest

```json
{
  "properties": {
    "image_data": {
      "type": "string",
      "title": "Image Data",
      "description": "DataURL or base64 encoded image string"
    },
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id",
      "description": "Optional associated garment identifier"
    }
  },
  "type": "object",
  "required": [
    "image_data"
  ],
  "title": "DirectPreprocessRequest",
  "description": "Payload for directly preprocessing an image payload."
}
```

### DirectPreprocessResponse

```json
{
  "properties": {
    "status": {
      "type": "string",
      "title": "Status",
      "default": "preprocessed"
    },
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id"
    },
    "reference_object_detected": {
      "type": "boolean",
      "title": "Reference Object Detected",
      "default": false
    },
    "reference_object_pixel_diameter": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reference Object Pixel Diameter"
    },
    "cutout_data_url": {
      "type": "string",
      "title": "Cutout Data Url",
      "description": "DataURL of the isolated PNG garment cutout"
    },
    "cutout_storage_path": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cutout Storage Path"
    }
  },
  "type": "object",
  "required": [
    "cutout_data_url"
  ],
  "title": "DirectPreprocessResponse",
  "description": "Direct preprocessing response with dataURL and metadata."
}
```

### ExportPdfRequest

```json
{
  "properties": {
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id",
      "description": "Garment record identifier",
      "default": "GMT-CUSTOM"
    },
    "garment_type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Type",
      "description": "Garment type (t_shirt, pants, dress)",
      "default": "t_shirt"
    },
    "size_label": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Size Label",
      "description": "Size label (S, M, L, XL)",
      "default": "M"
    },
    "panels": {
      "anyOf": [
        {
          "items": {
            "additionalProperties": true,
            "type": "object"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "title": "Panels",
      "description": "Computed panels list"
    },
    "cad_diagram_data_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cad Diagram Data Url",
      "description": "Base64 DataURL of CAD panels diagram"
    },
    "mockup_data_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Mockup Data Url",
      "description": "Base64 DataURL of AI mockup"
    }
  },
  "type": "object",
  "title": "ExportPdfRequest",
  "description": "Payload for exporting publication-grade 2-page pattern tech-pack PDF."
}
```

### GenerateMockupRequest

```json
{
  "properties": {
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id",
      "description": "UUID of the garment record"
    },
    "image_data": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Image Data",
      "description": "Direct base64 DataURL of garment cutout"
    },
    "garment_type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Type",
      "description": "Garment type override",
      "default": "t_shirt"
    },
    "size_label": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Size Label",
      "description": "Size label override (S, M, L, XL)",
      "default": "M"
    }
  },
  "type": "object",
  "title": "GenerateMockupRequest",
  "description": "Request payload for generating AI mockup."
}
```

### GenerateMockupResponse

```json
{
  "properties": {
    "status": {
      "type": "string",
      "title": "Status",
      "description": "'ready' or 'unavailable'"
    },
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id",
      "description": "Garment record UUID"
    },
    "mockup_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Mockup Url",
      "description": "Signed URL to AI mockup image in Storage"
    },
    "mockup_data_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Mockup Data Url",
      "description": "Direct DataURL of AI mockup image"
    },
    "overlay_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Overlay Url",
      "description": "Signed URL to cut-line overlay in Storage"
    },
    "cached": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cached",
      "description": "True if retrieved from database cache",
      "default": false
    },
    "message": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Message",
      "description": "Informational message or reason for fallback"
    }
  },
  "type": "object",
  "required": [
    "status"
  ],
  "title": "GenerateMockupResponse",
  "description": "Response payload for AI mockup generation. Returns status: 'unavailable' on error."
}
```

### GeneratePanelsRequest

```json
{
  "properties": {
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id",
      "description": "UUID of the garment record"
    },
    "garment_type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Type",
      "description": "Garment type override",
      "default": "t_shirt"
    },
    "size_label": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Size Label",
      "description": "Size label override (S, M, L, XL)",
      "default": "M"
    }
  },
  "type": "object",
  "title": "GeneratePanelsRequest",
  "description": "Request payload for panel decomposition."
}
```

### GeneratePanelsResponse

```json
{
  "properties": {
    "status": {
      "type": "string",
      "title": "Status",
      "description": "Status code",
      "default": "success"
    },
    "garment_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Garment Id",
      "description": "Garment ID",
      "default": "direct_session"
    },
    "garment_type": {
      "type": "string",
      "title": "Garment Type",
      "description": "Garment type",
      "default": "t_shirt"
    },
    "size_label": {
      "type": "string",
      "title": "Size Label",
      "description": "Garment size",
      "default": "M"
    },
    "computed_panels": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Computed Panels",
      "description": "List of panel objects with dimensions in cm and inches"
    }
  },
  "type": "object",
  "required": [
    "computed_panels"
  ],
  "title": "GeneratePanelsResponse",
  "description": "Response payload containing computed panels geometry and dimensions."
}
```

### HTTPValidationError

```json
{
  "properties": {
    "detail": {
      "items": {
        "$ref": "#/components/schemas/ValidationError"
      },
      "type": "array",
      "title": "Detail"
    }
  },
  "type": "object",
  "title": "HTTPValidationError"
}
```

### PreprocessResponse

```json
{
  "properties": {
    "garment_id": {
      "type": "string",
      "title": "Garment Id",
      "description": "Unique ID of the garment record"
    },
    "status": {
      "type": "string",
      "title": "Status",
      "description": "Processing status, e.g. 'preprocessed'"
    },
    "reference_object_detected": {
      "type": "boolean",
      "title": "Reference Object Detected",
      "description": "True if a reference coin was detected in frame"
    },
    "reference_object_pixel_diameter": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reference Object Pixel Diameter",
      "description": "Diameter of the detected reference coin in pixels"
    },
    "cutout_image_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cutout Image Url",
      "description": "Storage path of the background-removed PNG cutout"
    }
  },
  "type": "object",
  "required": [
    "garment_id",
    "status",
    "reference_object_detected"
  ],
  "title": "PreprocessResponse",
  "description": "Response payload returned upon completing garment preprocessing."
}
```

### ValidationError

```json
{
  "properties": {
    "loc": {
      "items": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "integer"
          }
        ]
      },
      "type": "array",
      "title": "Location"
    },
    "msg": {
      "type": "string",
      "title": "Message"
    },
    "type": {
      "type": "string",
      "title": "Error Type"
    },
    "input": {
      "title": "Input"
    },
    "ctx": {
      "type": "object",
      "title": "Context"
    }
  },
  "type": "object",
  "required": [
    "loc",
    "msg",
    "type"
  ],
  "title": "ValidationError"
}
```
