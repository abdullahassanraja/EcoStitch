"""On-request local guide generation, protected by current cutting confirmation."""
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel
from app.services import stitching_store

router=APIRouter(prefix='/garments/{garment_id}/stitching-guide',tags=['Stitching guides'])


class Generate(BaseModel):
    personalize:bool=False


def run(function,*args):
    try:return function(*args)
    except LookupError as exc:raise HTTPException(status_code=404,detail=str(exc)) from exc
    except ValueError as exc:raise HTTPException(status_code=409,detail=str(exc)) from exc


@router.get('')
def state(garment_id:str):return run(stitching_store.state,garment_id)


@router.get('/stored')
def stored(garment_id:str):return run(stitching_store.stored,garment_id)


@router.post('')
def generate(garment_id:str,payload:Generate):return run(stitching_store.generate,garment_id,payload.personalize)
