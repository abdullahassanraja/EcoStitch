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
    available_stock:int|None=Field(default=None,ge=0,le=10000,strict=True)
    delivery_fee_minor:int|None=Field(default=None,ge=0,le=100_000_000,strict=True)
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


class DeliveryAddress(BaseModel):
    full_name:str=Field(min_length=2,max_length=80)
    phone:str=Field(min_length=7,max_length=24,pattern=r'^\+?[0-9 ()-]+$')
    address:str=Field(min_length=10,max_length=300)
    city:str=Field(min_length=2,max_length=80)
    postal_code:str=Field(default='',max_length=12,pattern=r'^[A-Za-z0-9 -]*$')
    country:Literal['Pakistan']='Pakistan'


class Checkout(BaseModel):
    listing_id:str=Field(min_length=1,max_length=80)
    listing_version:int=Field(ge=1)
    quantity:int=Field(default=1,ge=1,le=99,strict=True)
    idempotency_key:str=Field(min_length=16,max_length=100)
    delivery:DeliveryAddress


@router.post('/orders',status_code=201)
def checkout(payload:Checkout):
    from app.services.orders import create
    data=payload.model_dump()
    data['delivery']={key:' '.join(value.split()) for key,value in data['delivery'].items()}
    if len(data['delivery']['full_name'])<2 or len(data['delivery']['address'])<10 or len(data['delivery']['city'])<2:
        raise HTTPException(422,'Enter a complete delivery name, address and city')
    if not 7<=sum(c.isdigit() for c in data['delivery']['phone'])<=15:raise HTTPException(422,'Enter a valid contact phone number')
    return invoke(create,data)


@router.get('/orders')
def my_orders(view:Literal['purchases','sales']='purchases',status:Literal['pending','confirmed','dispatched','delivered','cancelled','rejected']|None=None,page:int=Query(default=1,ge=1),page_size:int=Query(default=12,ge=1,le=24)):
    from app.services.orders import orders
    return invoke(orders,view,status,page,page_size)


@router.get('/orders/{identifier}')
def order_detail(identifier:str):
    from app.services.orders import get_order
    return invoke(get_order,identifier)


class OrderAction(BaseModel):
    action:Literal['confirm','reject','cancel','dispatch','deliver']
    version:int=Field(ge=1)
    carrier:str=Field(default='',max_length=80)
    tracking_reference:str=Field(default='',max_length=100)
    cod_collected:bool=False


@router.post('/orders/{identifier}/status')
def order_action(identifier:str,payload:OrderAction):
    from app.services.orders import transition
    return invoke(transition,identifier,payload.model_dump())


@router.get('/orders/{identifier}/photo')
def order_photo(identifier:str):
    from app.services.orders import photo
    return FileResponse(invoke(photo,identifier),media_type='image/jpeg')


class ListingReport(BaseModel):
    reason:Literal['misleading','prohibited','harassment','other']
    details:str=Field(default='',max_length=1000)


@router.post('/listings/{identifier}/reports',status_code=201)
def report_listing(identifier:str,payload:ListingReport):
    from app.services import moderation
    return invoke(moderation.create,identifier,payload.reason,payload.details)


def admin_invoke(action,*args):
    try:return action(*args)
    except PermissionError as exc:raise HTTPException(403,str(exc)) from exc
    except LookupError as exc:raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:raise HTTPException(409,str(exc)) from exc


@router.get('/moderation/access')
def moderation_access():
    from app.services import moderation
    return {'is_admin':moderation.is_admin()}


@router.get('/moderation/reports')
def reports(status:Literal['open','reviewed','dismissed']='open',page:int=Query(default=1,ge=1)):
    from app.services import moderation
    return admin_invoke(moderation.queue,status,page)


class ReportReview(BaseModel):
    status:Literal['reviewed','dismissed']
    note:str=Field(min_length=3,max_length=1000)
    version:int=Field(ge=1)


@router.post('/moderation/reports/{identifier}/review')
def review_report(identifier:str,payload:ReportReview):
    from app.services import moderation
    return admin_invoke(moderation.review,identifier,payload.status,payload.note,payload.version)


@router.get('/moderation/listings')
def moderation_listings(hidden:bool=False,page:int=Query(default=1,ge=1)):
    from app.services import moderation
    return admin_invoke(moderation.listing_queue,hidden,page)


@router.get('/moderation/listings/{identifier}')
def moderation_listing(identifier:str):
    from app.services import moderation
    return admin_invoke(moderation.listing_detail,identifier)


class VisibilityChange(BaseModel):
    hidden:bool
    note:str=Field(min_length=5,max_length=1000)
    version:int=Field(ge=1,strict=True)


@router.post('/moderation/listings/{identifier}/visibility')
def listing_visibility(identifier:str,payload:VisibilityChange):
    from app.services import moderation
    return admin_invoke(moderation.visibility,identifier,payload.hidden,payload.note,payload.version)


@router.get('/order-summary')
def order_summary():
    from app.services.orders import summary
    return invoke(summary)
