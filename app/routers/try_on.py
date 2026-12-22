"""Authenticated try-on preparation endpoints."""
from typing import Literal
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.routers.marketplace import invoke
from app.services import try_on as store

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


@router.get('/inputs/{identifier}/{kind}')
def image(identifier: str, kind: Literal['person', 'product']):
    return FileResponse(invoke(store.image_path, identifier, kind), media_type='image/jpeg')


@router.delete('/inputs/{identifier}')
def delete(identifier: str):
    return invoke(store.delete, identifier)
