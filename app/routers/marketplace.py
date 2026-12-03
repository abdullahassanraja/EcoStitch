"""Phase 1: published catalogue and owner-managed listings. No orders/payments."""
from typing import Literal,Annotated
from fastapi import APIRouter,HTTPException,Query
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from app.services import marketplace as store

router=APIRouter(prefix='/marketplace',tags=['Marketplace'])
Category=Literal['Bag','Accessory','Home','Clothing']


class ListingInput(BaseModel):
    title:str=Field(min_length=3,max_length=100)
    description:str=Field(min_length=10,max_length=2000)
    category:Category
    price_minor:int=Field(gt=0,le=100_000_000,strict=True)
    status:Literal['draft','published']='draft'
    images:list[Annotated[str,Field(max_length=8_100_000)]]=Field(default_factory=list,max_length=4)
    version:int|None=Field(default=None,ge=1)


def invoke(action,*args,**kwargs):
    try:return action(*args,**kwargs)
    except LookupError as exc:raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:raise HTTPException(409,str(exc)) from exc
    except PermissionError as exc:raise HTTPException(401,str(exc)) from exc


@router.get('/listings')
def browse(query:str=Query(default='',max_length=100),category:Category|None=None,
           sort:Literal['newest','price_asc','price_desc']='newest',mine:bool=False,
           status:Literal['draft','published','archived']|None=None,
           page:int=Query(default=1,ge=1),page_size:int=Query(default=12,ge=1,le=24),seller:str|None=None):
    return invoke(store.listings,query,category,sort,mine,status,page,page_size,seller)


@router.post('/listings',status_code=201)
def create(payload:ListingInput):
    if payload.version is not None:raise HTTPException(422,'New listings must not include a version')
    return invoke(store.save,payload.model_dump())


@router.get('/listings/{identifier}')
def detail(identifier:str):return invoke(store.get_listing,identifier)


@router.put('/listings/{identifier}')
def edit(identifier:str,payload:ListingInput):
    if payload.version is None:raise HTTPException(422,'Include the listing version when editing')
    # Check ownership before processing any supplied images.
    listing=invoke(store.get_listing,identifier)
    if not listing['is_owner']:raise HTTPException(404,'Listing not found')
    return invoke(store.save,payload.model_dump(),identifier)


class ListingState(BaseModel):
    status:Literal['archived','draft']
    version:int=Field(ge=1)


@router.post('/listings/{identifier}/status')
def archive_restore(identifier:str,payload:ListingState):return invoke(store.set_status,identifier,payload.status,payload.version)


@router.get('/media/{identifier}')
def media(identifier:str):return FileResponse(invoke(store.photo,identifier),media_type='image/jpeg')


@router.get('/sellers/{identifier}')
def seller(identifier:str):return invoke(store.seller,identifier)
