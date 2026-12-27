"""Hybrid panel review endpoints; assets and records inherit project ownership."""
from typing import Annotated
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.routers.measurements import execute
from app.services import panel_store

router = APIRouter(prefix='/garments', tags=['Panel review'])


class Review(BaseModel):
    prediction_id: str = Field(min_length=1, max_length=64)
    masks: dict[str, Annotated[str, Field(max_length=14_000_000)]] | None = None
    labels: dict[str, str] | None = None
    review_acknowledged: bool = False
    expected_confirmation_id: str | None = Field(default=None, max_length=64)


@router.get('/{garment_id}/panels')
def state(garment_id: str): return execute(panel_store.state, garment_id)


@router.get('/{garment_id}/panels/patterns')
def patterns(garment_id: str): return execute(panel_store.patterns, garment_id)


@router.post('/{garment_id}/panels/predict')
def predict(garment_id: str): return execute(panel_store.predict, garment_id, regenerate=True)


@router.post('/{garment_id}/panels/confirm')
def confirm(garment_id: str, payload: Review): return execute(panel_store.confirm, garment_id, **payload.model_dump())
