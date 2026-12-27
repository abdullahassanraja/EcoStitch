"""Owner-scoped AI-assisted inspection and explicit human confirmation."""
from typing import Annotated
from fastapi import APIRouter
from pydantic import BaseModel,Field
from app.routers.measurements import execute
from app.services import damage_store

router=APIRouter(prefix='/garments',tags=['Damage review'])


class Review(BaseModel):
    prediction_id:str=Field(min_length=1,max_length=64)
    masks:dict[str,Annotated[str,Field(max_length=14_000_000)]]|None=None
    clearance_cm:float=Field(default=.5,ge=0,le=5,allow_inf_nan=False)
    review_acknowledged:bool=False
    expected_confirmation_id:str|None=Field(default=None,max_length=64)


@router.get('/{garment_id}/damage')
def state(garment_id:str):return execute(damage_store.state,garment_id)


@router.post('/{garment_id}/damage/predict')
def predict(garment_id:str):return execute(damage_store.predict,garment_id)


@router.post('/{garment_id}/damage/preview')
def preview(garment_id:str,payload:Review):return execute(damage_store.preview,garment_id,**payload.model_dump())


@router.post('/{garment_id}/damage/confirm')
def confirm(garment_id:str,payload:Review):return execute(damage_store.confirm,garment_id,**payload.model_dump())
