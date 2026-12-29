"""Owned Sprint 6 generation, numeric corrections, confirmation and export."""
from typing import Optional
from fastapi import APIRouter,HTTPException,Query
from fastapi.responses import Response
from pydantic import BaseModel,Field
from app.services import cutting_store

router=APIRouter(prefix='/garments/{garment_id}',tags=['Cutting and product previews'])


class Placement(BaseModel):
    stock_id:str=Field(min_length=1,max_length=100)
    piece_id:str=Field(pattern=r'^\d+:\d+$')
    x_cm:float=Field(ge=0,le=500,allow_inf_nan=False)
    y_cm:float=Field(ge=0,le=500,allow_inf_nan=False)
    rotated:bool=False


class Generate(BaseModel):
    placements:Optional[list[Placement]]=Field(default=None,max_length=100)
    alternate:bool=False
    expected_preview_id:Optional[str]=None


class Confirm(BaseModel):
    preview_id:str
    review_acknowledged:bool=False


def run(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except LookupError as exc:raise HTTPException(status_code=404,detail=str(exc)) from exc
    except ValueError as exc:raise HTTPException(status_code=409,detail=str(exc)) from exc


@router.get('/cutting-review')
def state(garment_id:str):return run(cutting_store.state,garment_id)


@router.post('/cutting-review')
def generate(garment_id:str,payload:Generate):
    values=None if payload.placements is None else [p.model_dump() for p in payload.placements]
    return run(cutting_store.generate,garment_id,values,payload.alternate,payload.expected_preview_id)


@router.post('/cutting-review/confirm')
def confirm(garment_id:str,payload:Confirm):
    if not payload.review_acknowledged:raise HTTPException(status_code=422,detail='Explicitly confirm the cutting preview review')
    return run(cutting_store.confirm,garment_id,payload.preview_id)


@router.get('/cutting-photo-overlay.png')
def photo_overlay(garment_id: str, preview_id: str = Query(min_length=1, max_length=64)):
    raw = run(cutting_store.photo_overlay, garment_id, preview_id)
    return Response(raw, media_type='image/png', headers={'Cache-Control': 'private, no-store'})


@router.get('/cutting-pattern.pdf')
def pdf(garment_id:str,paper:str=Query(default='A4',pattern='^(A4|Letter)$')):
    raw=run(cutting_store.pdf,garment_id,paper)
    return Response(raw,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="ecostitch-cutting-{paper}.pdf"'})
