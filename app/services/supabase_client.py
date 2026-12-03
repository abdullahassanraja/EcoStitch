"""Supabase Client Service for EcoStitch.

Initializes the Supabase client using the service_role secret key to bypass Row-Level Security
for trusted server-side operations (Storage downloads, cutouts, and status updates).
"""

import logging
from typing import Any, Dict, Optional
from supabase import Client, create_client
from app.config import settings

logger = logging.getLogger("ecostitch.supabase")
_supabase_client: Optional[Client] = None


def get_supabase_client() -> Client:
    """Returns the singleton Supabase client initialized with service_role or anon key."""
    global _supabase_client
    if _supabase_client is None:
        auth_key = settings.SUPABASE_SERVICE_ROLE_KEY
        if not auth_key or "your-supabase-service-role" in auth_key:
            auth_key = settings.SUPABASE_ANON_KEY
        _supabase_client = create_client(
            settings.SUPABASE_URL,
            auth_key,
        )
    return _supabase_client


def get_garment_by_id(garment_id: str) -> Optional[Dict[str, Any]]:
    """Fetches a garment row from the garments table by ID.

    Returns None if the record does not exist.
    """
    client = get_supabase_client()
    try:
        response = (
            client.from_(settings.GARMENTS_TABLE)
            .select("*")
            .eq("id", garment_id)
            .maybe_single()
            .execute()
        )
        return response.data
    except Exception as e:
        raise RuntimeError(f"Database error while querying garment '{garment_id}': {e}") from e


def update_garment_status(garment_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    """Updates a garment record in the garments table with the provided fields."""
    client = get_supabase_client()
    try:
        response = (
            client.from_(settings.GARMENTS_TABLE)
            .update(updates)
            .eq("id", garment_id)
            .execute()
        )
        if response.data and len(response.data) > 0:
            return response.data[0]
        raise RuntimeError("Garment update returned no saved row")
    except Exception as e:
        raise RuntimeError(f"Database error while updating garment '{garment_id}': {e}") from e


def download_garment_image(storage_path: str) -> bytes:
    """Downloads raw image bytes from the garment-images bucket given its storage path.

    Supports relative path (e.g. "{user_id}/{filename}.jpg") or full Supabase URL.
    """
    client = get_supabase_client()

    # Clean storage path if a full public or signed URL was stored
    clean_path = storage_path
    if clean_path.startswith("http://") or clean_path.startswith("https://"):
        marker = f"/{settings.STORAGE_BUCKET}/"
        if marker in clean_path:
            clean_path = clean_path.split(marker, 1)[1].split("?")[0]

    try:
        # download returns raw bytes
        image_bytes = client.storage.from_(settings.STORAGE_BUCKET).download(clean_path)
        if not image_bytes:
            raise ValueError(f"Downloaded empty file from storage path: {clean_path}")
        return image_bytes
    except Exception as e:
        raise RuntimeError(
            f"Failed to download image from Supabase Storage bucket '{settings.STORAGE_BUCKET}' "
            f"at path '{clean_path}': {e}"
        ) from e


def upload_cutout_image(storage_path: str, image_bytes: bytes) -> str:
    """Uploads background-removed PNG cutout bytes to Supabase Storage.

    E.g. storage_path: "{user_id}/{garment_id}_cutout.png"
    """
    return upload_storage_file(storage_path, image_bytes, content_type="image/png")


def safe_upload_cutout_image(storage_path: str, image_bytes: bytes) -> Optional[str]:
    """Safely uploads cutout bytes without raising unhandled exceptions in background workers."""
    try:
        return upload_cutout_image(storage_path, image_bytes)
    except Exception as e:
        logger.warning(f"Background upload to Supabase Storage skipped or failed: {e}")
        return None


def upload_storage_file(
    storage_path: str, file_bytes: bytes, content_type: str = "image/png"
) -> str:
    """Uploads arbitrary file bytes to Supabase Storage with upsert enabled."""
    client = get_supabase_client()
    clean_path = storage_path.split("?")[0]
    try:
        client.storage.from_(settings.STORAGE_BUCKET).upload(
            path=clean_path,
            file=file_bytes,
            file_options={"content-type": content_type, "upsert": "true"},
        )
        return clean_path
    except Exception as e:
        raise RuntimeError(
            f"Failed to upload file to Supabase Storage at '{clean_path}': {e}"
        ) from e


def create_signed_url(storage_path: str, expires_in: int = 3600) -> str:
    """Generates a signed read URL for a file in Supabase Storage.

    Falls back to public URL if signed URL generation is unavailable.
    """
    client = get_supabase_client()
    clean_path = storage_path
    marker = f"/{settings.STORAGE_BUCKET}/"
    if marker in clean_path:
        clean_path = clean_path.split(marker, 1)[1].split("?")[0]
    elif clean_path.startswith("http://") or clean_path.startswith("https://"):
        clean_path = clean_path.split("?")[0].split("/")[-1]

    try:
        res = client.storage.from_(settings.STORAGE_BUCKET).create_signed_url(
            clean_path, expires_in
        )
        if isinstance(res, dict):
            return res.get("signedURL") or res.get("signedUrl") or res.get("url") or str(res)
        return str(res)
    except Exception:
        # Fallback to get_public_url
        try:
            return client.storage.from_(settings.STORAGE_BUCKET).get_public_url(clean_path)
        except Exception:
            return f"{settings.SUPABASE_URL}/storage/v1/object/public/{settings.STORAGE_BUCKET}/{clean_path}"


def log_mockup_pair(
    garment_id: str,
    photo_path: str,
    overlay_path: str,
    mockup_path: str,
) -> Optional[Dict[str, Any]]:
    """Logs a successful mockup generation event in the 'mockup_pairs' table."""
    client = get_supabase_client()
    try:
        payload = {
            "garment_id": garment_id,
            "photo_path": photo_path,
            "overlay_path": overlay_path,
            "mockup_path": mockup_path,
        }
        res = client.from_("mockup_pairs").insert(payload).execute()
        if res.data and len(res.data) > 0:
            return res.data[0]
        return payload
    except Exception as e:
        import logging
        logging.getLogger("ecostitch.supabase").warning(
            f"Could not log to mockup_pairs table: {e}. Migration may need to be applied."
        )
        return None
