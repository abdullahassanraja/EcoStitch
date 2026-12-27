"""Owner-scoped fabric appearance review with a manual/unknown fallback."""
from typing import Literal
from fastapi import APIRouter
from pydantic import BaseModel,Field
from app.routers.measurements import execute
from app.services import fabric_store

router=APIRouter(prefix='/garments',tags=['Fabric review'])


class Review(BaseModel):
    prediction_id:str=Field(min_length=1,max_length=64)
    selection:Literal['cotton','cotton_mixed','denim','polyester','silk','viscose','wool','unknown']
    review_acknowledged:bool=False
    expected_confirmation_id:str|None=Field(default=None,max_length=64)


@router.get('/{garment_id}/fabric')
def state(garment_id:str):return execute(fabric_store.state,garment_id)


@router.post('/{garment_id}/fabric/predict')
def predict(garment_id:str):return execute(fabric_store.predict,garment_id)


@router.post('/{garment_id}/fabric/confirm')
def confirm(garment_id:str,payload:Review):return execute(fabric_store.confirm,garment_id,**payload.model_dump())
