"""Local-only persistence API. No cloud account is required."""
import base64
import binascii
import io
from PIL import Image, ImageOps, UnidentifiedImageError
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.services import local_store
from app.services.panel_generator import generate_panels_for_garment

router = APIRouter(prefix='/local', tags=['Local database'])


class UploadRequest(BaseModel):
    image_data: str = Field(..., max_length=28_000_000)
    garment_type: str = 't_shirt'
    size_label: str = 'M'


@router.post('/garments', status_code=201)
def upload_garment(payload: UploadRequest):
    try:
        generate_panels_for_garment(payload.garment_type, payload.size_label)
        raw = base64.b64decode(payload.image_data.split(',', 1)[-1], validate=True)
        if len(raw) > 20_000_000:
            raise ValueError('Image is larger than 20 MB')
        image = Image.open(io.BytesIO(raw))
        if image.width * image.height > 25_000_000:
            raise ValueError('Image exceeds 25 megapixels')
        image.load()
        output = io.BytesIO()
        ImageOps.exif_transpose(image).convert('RGBA').save(output, format='PNG')
    except (ValueError, binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    garment = local_store.create_garment(output.getvalue(), payload.garment_type.lower().strip(), payload.size_label.upper().strip())
    return {**garment, 'storage_path':garment['image_url'], 'image_url':local_store.create_signed_url(garment['image_url'])}


@router.get('/garments')
def projects():
    return local_store.list_garments()


@router.get('/garments/{garment_id}')
def project(garment_id: str):
    garment = local_store.get_garment_by_id(garment_id)
    if not garment:
        raise HTTPException(status_code=404, detail='Garment not found')
    return garment


class ProjectName(BaseModel):
    name: str = Field(max_length=80)


@router.put('/garments/{garment_id}/name')
def rename_project(garment_id: str, payload: ProjectName):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail='Enter a project name.')
    try:
        local_store.update_garment_status(garment_id, {'project_name': name})
    except ValueError as exc:
        raise HTTPException(status_code=404, detail='Garment not found') from exc
    return {'project_name': name}


@router.get('/sizes/{garment_type}')
def sizes(garment_type: str):
    try:
        return local_store.size_chart(garment_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/files/{storage_path:path}')
def local_file(storage_path: str):
    try:
        path = local_store.file_path(storage_path)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail='File not found') from exc
    from app.services.auth_service import may_read_file
    relative=str(path.relative_to(local_store.data_dir()/'files')).replace(chr(92),'/')
    if not may_read_file(relative) or not path.is_file():
        raise HTTPException(status_code=404, detail='File not found')
    return FileResponse(path)


class ProductSelection(BaseModel):
    product_id: str
    loss_percent: float = Field(default=10, ge=0, le=50, allow_inf_nan=False)


class CompletionRequest(BaseModel):
    weight_kg: float | None = Field(default=None, gt=0, le=20, allow_inf_nan=False)


@router.get('/green-meter')
def green_summary():
    from app.services.green_meter import summary
    return summary()


@router.get('/garments/{garment_id}/recommendations')
def recommended_products(garment_id: str, loss_percent: float = Query(default=10, ge=0, le=50)):
    from app.services.recommendations import recommend
    garment=local_store.get_garment_by_id(garment_id)
    if not garment:raise HTTPException(status_code=404,detail='Garment not found')
    try:return recommend(garment,loss_percent)
    except ValueError as exc:raise HTTPException(status_code=409,detail=str(exc)) from exc


@router.post('/garments/{garment_id}/selection')
def select_product(garment_id: str, payload: ProductSelection):
    import json
    from app.services.recommendations import recommend, fingerprint
    garment=local_store.get_garment_by_id(garment_id)
    if not garment:raise HTTPException(status_code=404,detail='Garment not found')
    try:result=recommend(garment,payload.loss_percent)
    except ValueError as exc:raise HTTPException(status_code=409,detail=str(exc)) from exc
    product=next((p for p in result['candidates'] if p['id']==payload.product_id),None)
    if not product:raise HTTPException(status_code=409,detail='This product did not pass the area and template-fit checks')
    selected={**product,'source_fingerprint':result['source_fingerprint'],'loss_percent':payload.loss_percent,'selected_at':local_store.now()}
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        current=json.loads(db.execute('SELECT document FROM garments WHERE id=?',(garment_id,)).fetchone()['document'])
        if current.get('status')=='upcycled':raise HTTPException(status_code=409,detail='Undo completion before changing the product')
        if any(current.get(key)!=garment.get(key) for key in ('segmentation_confirmation_id','measurement_confirmation_id','damage_confirmation_id','fabric_confirmation_id','panel_confirmation_id')):
            raise HTTPException(status_code=409,detail='Garment review changed; refresh recommendations')
        if fingerprint(current['computed_panels'])!=result['source_fingerprint']:raise HTTPException(status_code=409,detail='Source changed; refresh recommendations')
        current.update(selected_product=selected,updated_at=local_store.now())
        db.execute('UPDATE garments SET document=?,updated_at=? WHERE id=?',(json.dumps(current),current['updated_at'],garment_id))
    return selected


@router.put('/garments/{garment_id}/completion')
def complete_upcycle(garment_id: str, payload: CompletionRequest):
    from app.services.green_meter import complete
    try:return complete(garment_id,payload.weight_kg)
    except LookupError as exc:raise HTTPException(status_code=404,detail=str(exc)) from exc
    except ValueError as exc:raise HTTPException(status_code=409,detail=str(exc)) from exc


@router.delete('/garments/{garment_id}/completion')
def undo_upcycle(garment_id: str):
    from app.services.green_meter import undo
    try:undo(garment_id)
    except LookupError as exc:raise HTTPException(status_code=404,detail=str(exc)) from exc
    return {'status':'completion_removed'}


def _product_blueprint(garment_id):
    from app.services.product_blueprint import blueprint
    garment = local_store.get_garment_by_id(garment_id)
    if not garment:
        raise HTTPException(status_code=404, detail='Garment not found')
    try:
        return blueprint(garment)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get('/garments/{garment_id}/product-blueprint')
def product_blueprint(garment_id: str):
    return _product_blueprint(garment_id)


@router.get('/garments/{garment_id}/product-pattern.pdf')
def product_pattern_pdf(garment_id: str, paper: str = Query(default='A4', pattern='^(A4|Letter)$')):
    from fastapi.responses import Response
    from app.services.product_blueprint import pattern_pdf
    data = _product_blueprint(garment_id)
    try:document=pattern_pdf(data,paper)
    except ValueError as exc:raise HTTPException(status_code=409,detail=str(exc)) from exc
    return Response(document, media_type='application/pdf',
                    headers={'Content-Disposition':f'attachment; filename="ecostitch-{data["id"]}-{paper}.pdf"'})
