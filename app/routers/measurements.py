"""Owned landmark review, recalculation and measurement confirmation routes."""
from typing import Literal
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from app.services import calibration, measurement_store

router=APIRouter(tags=['Landmarks and measurements'])


class Point(BaseModel):
    name: str = Field(min_length=1,max_length=64)
    x: float = Field(allow_inf_nan=False)
    y: float = Field(allow_inf_nan=False)


class Review(BaseModel):
    prediction_id: str = Field(min_length=1,max_length=64)
    points: list[Point] = Field(min_length=1,max_length=16)
    mode: Literal['quick','accurate','manual']='quick'
    size_label: str | None=Field(default=None, min_length=1, max_length=8)
    manual: dict[str,float] | None=None
    plane_confirmed: bool=False
    expected_confirmation_id: str | None=Field(default=None,max_length=64)


def execute(function,*args,**kwargs):
    try:return function(*args,**kwargs)
    except LookupError as exc:raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:raise HTTPException(409,str(exc)) from exc


@router.get('/measurement-marker.svg')
def marker():
    return Response(calibration.printable_svg(),media_type='image/svg+xml',
        headers={'Content-Disposition':'attachment; filename="ecostitch-5cm-marker.svg"'})


@router.get('/garments/{garment_id}/measurements')
def get_state(garment_id:str):
    return execute(measurement_store.state,garment_id)


@router.post('/garments/{garment_id}/measurements/predict')
def predict(garment_id:str):
    return execute(measurement_store.predict,garment_id)


@router.post('/garments/{garment_id}/measurements/preview')
def preview(garment_id:str,payload:Review):
    return execute(measurement_store.calculate,garment_id,**payload.model_dump())


@router.post('/garments/{garment_id}/measurements/confirm')
def confirm(garment_id:str,payload:Review):
    return execute(measurement_store.confirm,garment_id,**payload.model_dump())
