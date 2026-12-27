"""Owned garment segmentation and explicit user confirmation."""
import hashlib
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services import local_store, segmentation, segmentation_store

router = APIRouter(prefix='/garments', tags=['Garment segmentation'])


class PredictRequest(BaseModel):
    strategy: Literal['auto', 'yolo_largest', 'rembg'] = 'auto'


class ConfirmRequest(BaseModel):
    prediction_id: str = Field(min_length=1, max_length=64)
    category: Literal['short_sleeve_top', 'long_sleeve_top', 'trousers', 'sleeved_dress', 'sleeveless_dress', 'other']
    mask_png: str | None = Field(default=None, max_length=14_000_000)
    expected_confirmation_id: str | None = Field(default=None, max_length=64)


@router.get('/{garment_id}/segmentation')
def get_segmentation(garment_id: str):
    try:
        return segmentation_store.get_state(garment_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post('/{garment_id}/segmentation/predict')
def predict_segmentation(garment_id: str, payload: PredictRequest):
    try:
        garment = segmentation_store.project(garment_id)
        if garment.get('status') == 'upcycled':
            raise ValueError('Undo completion before regenerating segmentation')
        path = local_store.file_path(garment['image_url'])
        metadata, content, model_mask = segmentation.predict(path, payload.strategy)
        metadata['source_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        return segmentation_store.save_prediction(garment_id, metadata, content, model_mask)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(503, 'Segmentation is unavailable; retry or use a clearer photo') from exc


@router.post('/{garment_id}/segmentation/confirm')
def confirm_segmentation(garment_id: str, payload: ConfirmRequest):
    try:
        return segmentation_store.confirm(garment_id, **payload.model_dump())
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
