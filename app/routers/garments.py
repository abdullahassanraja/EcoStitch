"""Garments Router for EcoStitch.

Implements Step 3: POST /garments/{garment_id}/preprocess
- Fetches uploaded image from local file storage
- Runs rembg background removal
- Performs OpenCV HoughCircles coin detection
- Uploads transparent cutout back to storage
- Updates database status and metadata
"""

import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.config import settings
from app.services.mockup_provider import get_mockup_provider
from app.services.panel_generator import generate_panels_for_garment
from app.services.panel_geometry import summarize_area
from app.services.photo_panels import PHOTO_PREVIEW_VERSION, split_photo_regions, validate_cuts
from app.services.panel_overlay import render_panels_overlay
from app.services.pdf_generator import generate_tailoring_pattern_pdf
from app.services.preprocessing import (
    detect_reference_coin,
    preprocess_and_clean_garment,
    remove_background,
)
from app.services.local_store import (
    create_signed_url,
    download_garment_image,
    get_garment_by_id,
    log_mockup_pair,
    safe_upload_cutout_image,
    update_garment_status,
    upload_cutout_image,
    upload_storage_file,
)

logger = logging.getLogger("ecostitch.garments")
router = APIRouter(prefix="/garments", tags=["Garments Preprocessing"])


class PreprocessResponse(BaseModel):
    """Response payload returned upon completing garment preprocessing."""

    garment_id: str = Field(..., description="Unique ID of the garment record")
    status: str = Field(..., description="Processing status, e.g. 'preprocessed'")
    reference_object_detected: bool = Field(
        ..., description="True if a reference coin was detected in frame"
    )
    reference_object_pixel_diameter: Optional[float] = Field(
        None, description="Diameter of the detected reference coin in pixels"
    )
    cutout_image_url: Optional[str] = Field(
        None, description="Storage path of the background-removed PNG cutout"
    )


import uuid


def is_valid_uuid(val: str) -> bool:
    """Checks if string is a valid UUID."""
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, AttributeError, TypeError):
        return False


@router.post(
    "/{garment_id}/preprocess",
    response_model=PreprocessResponse,
    status_code=status.HTTP_200_OK,
    summary="Preprocess garment image (background removal & coin detection)",
    responses={
        404: {"description": "Garment not found in database"},
        400: {"description": "Garment record has no image_url"},
        500: {"description": "Image download or rembg background removal failed"},
    },
)
async def preprocess_garment(garment_id: str) -> PreprocessResponse:
    """Executes the Step 3 Preprocessing Pipeline for an uploaded garment:

    1. Retrieves garment record from local SQLite table 'garments'.
    2. Updates status to 'preprocessing'.
    3. Downloads raw image bytes from storage bucket 'garment-images'.
    4. Removes the background using rembg (producing a PNG cutout).
    5. Detects a circular reference coin using OpenCV HoughCircles.
    6. Uploads the cutout back to storage as {user_id}/{garment_id}_cutout.png.
    7. Updates garment row to status='preprocessed' with metadata.
    8. Returns preprocessing results.
    """
    if not is_valid_uuid(garment_id):
        logger.warning(f"Garment ID '{garment_id}' is not a valid UUID format.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Garment '{garment_id}' was not found in the database (invalid UUID).",
        )

    # 1. Look up garment row in Supabase database
    try:
        garment = get_garment_by_id(garment_id)
    except Exception as e:
        logger.error(f"Error querying garment {garment_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database query failed: {e}",
        )

    if not garment:
        logger.warning(f"Garment not found: {garment_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Garment with ID '{garment_id}' was not found in the database.",
        )

    storage_path = garment.get("image_url")
    if not storage_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Garment '{garment_id}' has no associated 'image_url' (storage path).",
        )

    user_id = garment.get("user_id") or "anonymous"

    # 2. Update status to 'preprocessing' in the database
    try:
        update_garment_status(
            garment_id,
            {"status": "preprocessing", "error_message": None},
        )
    except Exception as e:
        logger.error(f"Failed to update status to 'preprocessing': {e}")
        # Non-fatal if DB is temporarily slow, but we proceed with pipeline

    # 3. Download image bytes from local file storage
    try:
        image_bytes = download_garment_image(storage_path)
    except Exception as e:
        error_msg = f"Failed to download garment image from storage path '{storage_path}': {e}"
        logger.error(error_msg)
        # Update garment record to failure state so it doesn't stay stuck
        try:
            update_garment_status(
                garment_id,
                {"status": "preprocessing_failed", "error_message": error_msg},
            )
        except Exception as db_err:
            logger.error(f"Failed to update error status: {db_err}")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_msg,
        )

    # 4. Run preprocessing pipeline (light/brightness adjustment, rembg, object isolation, zoom framing & coin detection)
    try:
        cutout_bytes, coin_detected, coin_diameter_px = preprocess_and_clean_garment(image_bytes)
    except Exception as e:
        error_msg = f"Garment preprocessing failed for garment '{garment_id}': {e}"
        logger.error(error_msg)
        try:
            update_garment_status(
                garment_id,
                {"status": "preprocessing_failed", "error_message": error_msg},
            )
        except Exception as db_err:
            logger.error(f"Failed to update error status: {db_err}")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_msg,
        )

    # 6. Upload cutout image to local file storage ({user_id}/{garment_id}_cutout.png)
    # Maintain user folder structure
    clean_storage_path = storage_path.split("?")[0]
    if "/" in clean_storage_path and not clean_storage_path.startswith("http"):
        folder_prefix = clean_storage_path.rsplit("/", 1)[0]
    else:
        folder_prefix = user_id

    cutout_storage_path = f"{folder_prefix}/{garment_id}_cutout.png"

    try:
        upload_cutout_image(cutout_storage_path, cutout_bytes)
    except Exception as e:
        error_msg = f"Failed to upload cutout image to '{cutout_storage_path}': {e}"
        logger.error(error_msg)
        try:
            update_garment_status(
                garment_id,
                {"status": "preprocessing_failed", "error_message": error_msg},
            )
        except Exception as db_err:
            logger.error(f"Failed to update error status: {db_err}")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_msg,
        )

    # 7. Update database record to 'preprocessed'
    update_payload = {
        "status": "preprocessed",
        "cutout_image_url": cutout_storage_path,
        "reference_object_detected": coin_detected,
        "reference_object_pixel_diameter": coin_diameter_px,
        "error_message": None,
        "segmentation_state": "review_required",
        "segmentation_confirmation_id": None,
        "measurement_prediction_id": None,
        "measurement_confirmation_id": None,
        "damage_prediction_id": None,
        "damage_confirmation_id": None,
        "area_summary": None,
        "computed_panels": None,
        "selected_product": None,
        "ai_mockup_path": None,
    }

    try:
        update_garment_status(garment_id, update_payload)
    except Exception as e:
        logger.error(f"Failed to record final preprocessed status: {e}")
        raise HTTPException(status_code=500, detail="Cutout created but database save failed; please retry") from e

    # 8. Return JSON Response
    return PreprocessResponse(
        garment_id=garment_id,
        status="preprocessed",
        reference_object_detected=coin_detected,
        reference_object_pixel_diameter=coin_diameter_px,
        cutout_image_url=create_signed_url(cutout_storage_path),
    )


class DirectPreprocessRequest(BaseModel):
    """Payload for directly preprocessing an image payload."""
    image_data: str = Field(..., description="DataURL or base64 encoded image string")
    garment_id: Optional[str] = Field(None, description="Optional associated garment identifier")


class DirectPreprocessResponse(BaseModel):
    """Direct preprocessing response with dataURL and metadata."""
    status: str = "preprocessed"
    garment_id: Optional[str] = None
    reference_object_detected: bool = False
    reference_object_pixel_diameter: Optional[float] = None
    cutout_data_url: str = Field(..., description="DataURL of the isolated PNG garment cutout")
    cutout_storage_path: Optional[str] = None


@router.post(
    "/preprocess-image",
    response_model=DirectPreprocessResponse,
    status_code=status.HTTP_200_OK,
    summary="Directly preprocess image bytes with lighting adjustment, object isolation, zoom framing, and rembg",
)
async def preprocess_image_direct(
    payload: DirectPreprocessRequest,
    background_tasks: BackgroundTasks,
) -> DirectPreprocessResponse:
    """Preprocesses an image directly sent from the web or mobile frontend:

    1. Decodes DataURL/base64 string to raw image bytes.
    2. Corrects EXIF orientation and normalizes resolution.
    3. Adjusts light & brightness (LAB adaptive CLAHE + auto-gamma).
    4. Runs neural network background removal (rembg u2netp).
    5. Isolates the main garment object (discarding stray table/background artifacts).
    6. Fits into frame by zoom-cropping around the bounding box.
    7. Detects reference coin via OpenCV HoughCircles.
    8. Encodes cutout to data:image/png;base64,... format for instant display.
    9. Enqueues non-blocking local file storage upload in background tasks.
    """
    import base64

    # 1. Parse raw image bytes
    raw_str = payload.image_data
    if "," in raw_str:
        raw_str = raw_str.split(",", 1)[1]

    try:
        image_bytes = base64.b64decode(raw_str)
    except Exception as e:
        logger.error(f"Failed to decode base64 image data: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid base64 image data: {e}",
        )

    # 2. Run full preprocessing pipeline
    try:
        cutout_bytes, coin_detected, coin_diameter_px = preprocess_and_clean_garment(image_bytes)
    except Exception as e:
        logger.error(f"Image preprocessing pipeline failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI image preprocessing failed: {e}",
        )

    # 3. Convert cutout bytes to DataURL
    b64_cutout = base64.b64encode(cutout_bytes).decode("utf-8")
    cutout_data_url = f"data:image/png;base64,{b64_cutout}"

    # 4. Asynchronous non-blocking background storage sync if garment_id provided
    storage_path = None
    if payload.garment_id:
        storage_path = f"processed/{payload.garment_id}_cutout.png"
        background_tasks.add_task(safe_upload_cutout_image, storage_path, cutout_bytes)

    return DirectPreprocessResponse(
        status="preprocessed",
        garment_id=payload.garment_id,
        reference_object_detected=False,
        reference_object_pixel_diameter=None,
        cutout_data_url=cutout_data_url,
        cutout_storage_path=storage_path,
    )


# ============================================================================
# STEP 5: PANELS GENERATION & AI MOCKUP PIPELINE
# ============================================================================


class GeneratePanelsRequest(BaseModel):
    """Request payload for panel decomposition."""

    garment_id: Optional[str] = Field(None, description="UUID of the garment record")
    garment_type: Optional[str] = Field(None, description="Garment type override")
    size_label: Optional[str] = Field(None, description="Size label override (S, M, L, XL)")


class GeneratePanelsResponse(BaseModel):
    """Response payload containing computed panels geometry and dimensions."""

    status: str = Field("success", description="Status code")
    garment_id: Optional[str] = Field("direct_session", description="Garment ID")
    garment_type: str = Field("t_shirt", description="Garment type")
    size_label: str = Field("M", description="Garment size")
    area_summary: Dict[str, Any] = Field(default_factory=dict)
    persistence_status: str = "not_requested"
    computed_panels: List[Dict[str, Any]] = Field(
        ..., description="List of panel objects with dimensions in cm and inches"
    )


class GenerateMockupRequest(BaseModel):
    """Request payload for generating AI mockup."""

    photo_cuts: Optional[Dict[str,float]] = None
    garment_id: Optional[str] = Field(None, description="UUID of the garment record")
    image_data: Optional[str] = Field(None, description="Direct base64 DataURL of garment cutout")
    garment_type: Optional[str] = Field("t_shirt", description="Garment type override")
    size_label: Optional[str] = Field("M", description="Size label override (S, M, L, XL)")


class GenerateMockupResponse(BaseModel):
    """Response payload for AI mockup generation. Returns status: 'unavailable' on error."""

    status: str = Field(..., description="'ready' or 'unavailable'")
    garment_id: Optional[str] = Field(None, description="Garment record UUID")
    mockup_url: Optional[str] = Field(None, description="Signed URL to AI mockup image in Storage")
    mockup_data_url: Optional[str] = Field(None, description="Direct DataURL of AI mockup image")
    overlay_url: Optional[str] = Field(None, description="Signed URL to cut-line overlay in Storage")
    render_kind: str = "photo_regions"
    renderer_version: int = PHOTO_PREVIEW_VERSION
    photo_cuts: Dict[str,float] = Field(default_factory=dict)
    visible_regions: List[Dict[str,Any]] = Field(default_factory=list)
    cached: Optional[bool] = Field(False, description="True if retrieved from database cache")
    message: Optional[str] = Field(None, description="Informational message or reason for fallback")


async def execute_generate_panels(
    garment_id: Optional[str] = None,
    garment_type_override: Optional[str] = None,
    size_label_override: Optional[str] = None,
) -> GeneratePanelsResponse:
    """Core logic to generate and persist garment decomposition panels."""
    g_id = garment_id or "direct_session"
    logger.info(f"Generating panels for garment '{g_id}'...")

    garment = None
    if garment_id and is_valid_uuid(garment_id):
        try:
            garment = get_garment_by_id(garment_id)
        except Exception as e:
            logger.warning(f"Could not load garment {garment_id} from database: {e}")

    # Determine garment type and size label
    resolved_type = (
        garment_type_override
        or (garment.get("garment_type") if garment else None)
        or "t_shirt"
    )
    resolved_size = (
        size_label_override
        or (garment.get("size_label") if garment else None)
        or "M"
    )

    if garment and garment.get('status') == 'upcycled' and (resolved_type != garment.get('garment_type') or resolved_size != garment.get('size_label')):
        raise HTTPException(status_code=409, detail='Undo completion before changing the source garment')
    try:
        panels = generate_panels_for_garment(resolved_type, resolved_size)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    persistence_status = 'not_requested' if not garment_id or not is_valid_uuid(garment_id) else 'unavailable'
    if garment:
        from app.services.measurement_store import require_confirmation
        from app.services.damage_store import source_panels
        try:
            confirmed_measurements=require_confirmation(garment_id)
            if resolved_size != garment['size_label']:
                raise ValueError('Confirm measurements again before changing the garment size')
            panels=source_panels(garment_id)
        except ValueError as exc:
            raise HTTPException(status_code=409,detail=str(exc)) from exc

    # Persist back to database if garment exists
    if garment and is_valid_uuid(garment_id):
        try:
            updates = {"computed_panels":panels, "garment_type":resolved_type,
                       "size_label":resolved_size, "area_summary":summarize_area(panels)}
            if garment.get('computed_panels') != panels:
                updates['ai_mockup_path'] = None
                updates['selected_product'] = None
            update_garment_status(garment_id, updates)
        except Exception as e:
            logger.warning(f"Could not persist computed_panels to database: {e}")
            persistence_status = "failed"
        else:
            persistence_status = "saved"

    return GeneratePanelsResponse(
        status="success",
        garment_id=g_id,
        garment_type=resolved_type,
        size_label=resolved_size,
        computed_panels=panels,
        area_summary=summarize_area(panels),
        persistence_status=persistence_status,
    )


async def execute_generate_ai_mockup(
    garment_id: Optional[str] = None,
    image_data: Optional[str] = None,
    garment_type_override: Optional[str] = None,
    size_label_override: Optional[str] = None,
    photo_cuts: Optional[Dict[str,float]] = None,
) -> GenerateMockupResponse:
    """Core logic for AI Mockup Generation:

    Deconstructs the uploaded garment into non-overlapping industry standard pattern panels.
    Supports direct image_data base64 payload as well as persistent garment_id records.
    """
    import base64
    try:
        validate_cuts(photo_cuts)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc

    if garment_id and is_valid_uuid(garment_id):
        # Saved projects use the confirmed server-side cutout, never a replacement client image.
        image_data = None

    g_type = (garment_type_override or "t_shirt").lower().strip()
    s_label = (size_label_override or "M").upper().strip()
    provider = get_mockup_provider()

    # Case A: Direct Base64 Image provided by Web/Mobile Frontend
    if image_data:
        try:
            raw_str = image_data
            if "," in raw_str:
                raw_str = raw_str.split(",", 1)[1]
            cutout_bytes = base64.b64decode(raw_str)

            mockup_bytes = await provider.generate_mockup(
                cutout_bytes=cutout_bytes,
                overlay_bytes=b"",
                garment_type=g_type,
                size_label=s_label,
                photo_cuts=photo_cuts,
            )

            if mockup_bytes:
                direct_metadata=split_photo_regions(cutout_bytes,g_type,photo_cuts)[3]
                b64_mockup = base64.b64encode(mockup_bytes).decode("utf-8")
                return GenerateMockupResponse(
                    status="ready",
                    garment_id=garment_id or "direct_session",
                    mockup_data_url=f"data:image/png;base64,{b64_mockup}",
                    cached=False,
                    photo_cuts=direct_metadata["photo_cuts"],
                    visible_regions=direct_metadata["visible_regions"],
                )
        except Exception as e:
            logger.error(f"Direct AI mockup generation failed: {e}")

    # Case B: UUID-based workflow
    g_id = garment_id or ""
    if not is_valid_uuid(g_id):
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=g_id,
            message="No direct image provided and garment_id is not a valid UUID",
        )

    try:
        garment = get_garment_by_id(g_id)
    except Exception as e:
        logger.error(f"Error retrieving garment '{g_id}': {e}")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message=f"Database query error: {e}",
        )

    if not garment:
        logger.warning(f"Garment '{garment_id}' not found in database.")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message="Garment record not found in database",
        )

    # 2. Ensure computed_panels exist
    computed_panels = garment.get("computed_panels")
    garment_type = garment.get("garment_type") or "t_shirt"
    size_label = garment.get("size_label") or "M"

    if not computed_panels:
        computed_panels = generate_panels_for_garment(garment_type, size_label)
        try:
            update_garment_status(garment_id, {"computed_panels": computed_panels})
        except Exception as e:
            logger.warning(f"Failed to cache computed_panels: {e}")

    # 3. Locate photo cutout path
    cutout_path = garment.get("cutout_image_url") or garment.get("image_url")
    if not cutout_path:
        logger.warning(f"Garment '{garment_id}' has no image/cutout path.")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message="No image or cutout found for this garment",
        )

    # 4. Download cutout photo from Storage
    try:
        cutout_bytes = download_garment_image(cutout_path)
    except Exception as e:
        logger.warning(f"Could not download cutout image from '{cutout_path}': {e}")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message="Unable to download garment cutout from storage",
        )

    if photo_cuts is None:
        photo_cuts = (garment.get('photo_preview_meta') or {}).get('photo_cuts')
    try:
        metadata = split_photo_regions(cutout_bytes,garment_type,photo_cuts)[3]
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
    cache_key = size_label + '_' + metadata['cache_key']
    existing_mockup_path = garment.get('ai_mockup_path')
    if existing_mockup_path and garment.get('photo_preview_key') == cache_key:
        try:
            download_garment_image(existing_mockup_path)
            return GenerateMockupResponse(status='ready',garment_id=garment_id,
                mockup_url=create_signed_url(existing_mockup_path),cached=True,
                photo_cuts=metadata['photo_cuts'],visible_regions=metadata['visible_regions'],message=metadata['note'])
        except (OSError,ValueError):
            pass

    # 5. Render deterministic overlay PNG from computed_panels (Pillow)
    try:
        overlay_bytes = render_panels_overlay(computed_panels)
    except Exception as e:
        logger.warning(f"Pillow overlay generation failed: {e}")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message=f"Panel overlay generation failed: {e}",
        )

    # 6. Upload overlay PNG to Storage
    user_id = garment.get("user_id") or "anonymous"
    overlay_storage_path = f"{user_id}/{garment_id}_overlay.png"
    try:
        upload_storage_file(overlay_storage_path, overlay_bytes, content_type="image/png")
    except Exception as e:
        logger.warning(f"Failed to upload overlay to storage: {e}")

    # 7. Call active MockupProvider (Gemini image editing with cutout + overlay)
    provider = get_mockup_provider()
    try:
        mockup_bytes = await provider.generate_mockup(
            cutout_bytes=cutout_bytes,
            overlay_bytes=overlay_bytes,
            garment_type=garment_type,
            size_label=size_label,
            photo_cuts=photo_cuts,
        )
    except Exception as e:
        logger.warning(f"MockupProvider error: {e}")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message=f"AI mockup generation error: {e}",
        )

    if not mockup_bytes:
        logger.warning("MockupProvider returned empty bytes. Falling back to unavailable.")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message="AI mockup generation is currently unavailable. Using static diagram.",
        )

    # 8. Upload result to Storage
    mockup_storage_path = f"{user_id}/{garment_id}_photo_{cache_key}.png"
    try:
        upload_storage_file(mockup_storage_path, mockup_bytes, content_type="image/png")
    except Exception as e:
        logger.warning(f"Failed to upload generated mockup to storage: {e}")
        return GenerateMockupResponse(
            status="unavailable",
            garment_id=garment_id,
            message="Failed to persist mockup to storage",
        )

    # 9. Save path in garments.ai_mockup_path
    try:
        update_garment_status(garment_id, {"ai_mockup_path": mockup_storage_path,"photo_preview_key":cache_key,"photo_preview_version":PHOTO_PREVIEW_VERSION,"photo_preview_meta":metadata})
    except Exception as e:
        logger.warning(f"Failed to update garments.ai_mockup_path: {e}")

    # 10. Log a row in mockup_pairs (garment_id, photo_path, overlay_path, mockup_path, created_at) with RLS
    try:
        log_mockup_pair(
            garment_id=garment_id,
            photo_path=cutout_path,
            overlay_path=overlay_storage_path,
            mockup_path=mockup_storage_path,
        )
    except Exception as e:
        logger.warning(f"Failed to log mockup pair: {e}")

    # 11. Return signed URL
    try:
        signed_url = create_signed_url(mockup_storage_path, expires_in=3600)
    except Exception:
        return GenerateMockupResponse(status="unavailable",garment_id=garment_id,message="Could not access the saved photo preview. Please retry.")

    return GenerateMockupResponse(
        status="ready",
        garment_id=garment_id,
        mockup_url=signed_url,
        overlay_url=create_signed_url(overlay_storage_path, expires_in=3600),
        photo_cuts=metadata["photo_cuts"],visible_regions=metadata["visible_regions"],message=metadata["note"],
        cached=False,
    )


@router.post(
    "/generate-panels",
    response_model=GeneratePanelsResponse,
    status_code=status.HTTP_200_OK,
    summary="Compute garment panels from garment type and size",
)
async def generate_panels_post(payload: GeneratePanelsRequest) -> GeneratePanelsResponse:
    """Generates deterministic pattern panel decomposition."""
    return await execute_generate_panels(
        garment_id=payload.garment_id,
        garment_type_override=payload.garment_type,
        size_label_override=payload.size_label,
    )


@router.post(
    "/{garment_id}/generate-panels",
    response_model=GeneratePanelsResponse,
    status_code=status.HTTP_200_OK,
    summary="Compute garment panels by garment_id path param",
)
async def generate_panels_by_id(garment_id: str) -> GeneratePanelsResponse:
    """Generates deterministic pattern panel decomposition by garment ID."""
    return await execute_generate_panels(garment_id=garment_id)


@router.post(
    "/generate-ai-mockup",
    response_model=GenerateMockupResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI Mockup of garment split into panels",
)
async def generate_ai_mockup_post(payload: GenerateMockupRequest) -> GenerateMockupResponse:
    """Generates or retrieves AI mockup of garment with panel cut lines."""
    return await execute_generate_ai_mockup(
        garment_id=payload.garment_id,
        image_data=payload.image_data,
        garment_type_override=payload.garment_type,
        size_label_override=payload.size_label,
        photo_cuts=payload.photo_cuts,
    )


@router.post(
    "/{garment_id}/generate-ai-mockup",
    response_model=GenerateMockupResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI Mockup by garment_id path param",
)
async def generate_ai_mockup_by_id(garment_id: str) -> GenerateMockupResponse:
    """Generates or retrieves AI mockup by garment ID."""
    return await execute_generate_ai_mockup(garment_id=garment_id)


class ExportPdfRequest(BaseModel):
    """Payload for exporting publication-grade 2-page pattern tech-pack PDF."""
    garment_id: Optional[str] = Field("GMT-CUSTOM", description="Garment record identifier")
    garment_type: Optional[str] = Field("t_shirt", description="Garment type (t_shirt, pants, dress)")
    size_label: Optional[str] = Field("M", description="Size label (S, M, L, XL)")
    panels: Optional[List[Dict[str, Any]]] = Field(None, description="Computed panels list")
    cad_diagram_data_url: Optional[str] = Field(None, description="Base64 DataURL of CAD panels diagram")
    mockup_data_url: Optional[str] = Field(None, description="Base64 DataURL of AI mockup")


@router.post(
    "/export-pdf",
    summary="Download publication-grade 2-page tailoring CAD pattern & mockup PDF",
)
async def export_pattern_pdf_endpoint(payload: ExportPdfRequest):
    """Generates and returns an authentic 2-page apparel manufacturing tech-pack PDF:
    - Page 1: CAD Pattern Panels (Non-overlapping) & BOM measurements table.
    - Page 2: Fabric Deconstruction & 3-Pane Tailoring Mockup.
    """
    import base64

    cad_bytes = None
    if payload.cad_diagram_data_url:
        try:
            raw = payload.cad_diagram_data_url
            if "," in raw:
                raw = raw.split(",", 1)[1]
            cad_bytes = base64.b64decode(raw)
        except Exception as e:
            logger.warning(f"Failed to decode CAD diagram data URL: {e}")

    mockup_bytes = None
    if payload.mockup_data_url:
        try:
            raw = payload.mockup_data_url
            if "," in raw:
                raw = raw.split(",", 1)[1]
            mockup_bytes = base64.b64decode(raw)
        except Exception as e:
            logger.warning(f"Failed to decode Mockup data URL: {e}")

    if mockup_bytes is None and payload.garment_id and is_valid_uuid(payload.garment_id):
        garment = get_garment_by_id(payload.garment_id)
        if garment and garment.get('ai_mockup_path') and garment.get('photo_preview_version') == PHOTO_PREVIEW_VERSION:
            try:
                mockup_bytes = download_garment_image(garment['ai_mockup_path'])
            except OSError:
                pass

    g_type = payload.garment_type or "t_shirt"
    s_label = payload.size_label or "M"
    # Regenerate canonical geometry: never trust client-supplied area or shape data.
    try:
        panels_list = generate_panels_for_garment(g_type, s_label)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        pdf_bytes = generate_tailoring_pattern_pdf(
            garment_id=payload.garment_id or "GMT-CUSTOM",
            garment_type=g_type,
            size_label=s_label,
            panels_list=panels_list,
            cad_diagram_bytes=cad_bytes,
            mockup_bytes=mockup_bytes,
        )
    except Exception as e:
        logger.error(f"Error compiling pattern PDF: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to build PDF tech-pack: {e}",
        )

    safe_id = (payload.garment_id or "custom").replace("/", "_").replace("\\", "_")
    filename = f"EcoStitch_Pattern_{safe_id}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )
