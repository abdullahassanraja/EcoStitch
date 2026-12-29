"""Authenticated try-on preparation endpoints."""
from typing import Literal
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.routers.marketplace import invoke
from app.services import try_on as store,try_on_jobs as jobs

router = APIRouter(prefix='/try-on', tags=['Virtual try-on'])


class Preparation(BaseModel):
    person_image: str = Field(min_length=1, max_length=8_100_000)
    product_image: str = Field(min_length=1, max_length=8_100_000)
    category: Literal['tops', 'bottoms', 'one-pieces', 'tote']


@router.get('/capabilities')
def capabilities():
    return store.capabilities()


@router.post('/inputs', status_code=201)
def prepare(payload: Preparation):
    return invoke(store.prepare, payload.person_image, payload.product_image, payload.category)


@router.get('/inputs')
def preparations():return invoke(store.preparations)


@router.get('/inputs/{identifier}/{kind}')
def image(identifier: str, kind: Literal['person', 'product']):
    return FileResponse(invoke(store.image_path, identifier, kind), media_type='image/jpeg',headers={'Cache-Control':'private, no-store'})


@router.delete('/inputs/{identifier}')
def delete(identifier: str):
    return invoke(store.delete, identifier)


class Generation(BaseModel):
    input_id:str=Field(min_length=1,max_length=100)
    remote_processing_consent:bool=Field(strict=True)
    photo_type:Literal['model','flat-lay']='flat-lay'
    project_id:str|None=Field(default=None,max_length=100)


@router.post('/jobs',status_code=202)
def generate(payload:Generation):
    return invoke(jobs.create,payload.input_id,payload.remote_processing_consent,payload.photo_type,payload.project_id)


@router.get('/jobs')
def history():return invoke(jobs.history)


@router.get('/jobs/{identifier}')
def state(identifier:str):return invoke(jobs.state,identifier)


@router.post('/jobs/{identifier}/save')
def save(identifier:str):return invoke(jobs.mark_saved,identifier)


class ProjectName(BaseModel):
    name:str=Field(max_length=80)


@router.put('/jobs/{identifier}/name')
def rename(identifier:str,payload:ProjectName):return invoke(jobs.rename,identifier,payload.name)


@router.get('/jobs/{identifier}/image')
def result(identifier:str,download:bool=False):
    return FileResponse(invoke(jobs.image,identifier),media_type='image/jpeg',filename='ecostitch-try-on.jpg' if download else None,
                        headers={'Cache-Control':'private, no-store'})
