"""Append-only damage inspection linked to current segmentation and measurements."""
import base64
import json
from uuid import uuid4
from app.services import damage,measurement_store,measurements,local_store,segmentation_store


def schema(db):
    for table in ('damage_predictions','damage_confirmations'):
        db.execute(f'CREATE TABLE IF NOT EXISTS {table} (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL)')


def state(garment_id):
    garment=segmentation_store.project(garment_id)
    with local_store.connection() as db:
        schema(db)
        prediction=segmentation_store.record(db,'damage_predictions',garment.get('damage_prediction_id'),garment_id)
        confirmed=segmentation_store.record(db,'damage_confirmations',garment.get('damage_confirmation_id'),garment_id)
    for key in ('segmentation_confirmation_id','measurement_confirmation_id'):
        if not garment.get(key) or (prediction and prediction[key]!=garment[key]):prediction=confirmed=None
    if confirmed and (not prediction or confirmed['prediction_id']!=prediction['id']):confirmed=None
    segmentation=segmentation_store.get_state(garment_id)
    return dict(garment_id=garment_id,prediction=prediction,confirmed=confirmed,classes=list(damage.CLASSES),
        garment_mask_url=(segmentation['confirmed'] or {}).get('mask_url'),
        original_image_url=local_store.create_signed_url(garment['image_url']),requires_confirmation=confirmed is None)


def predict(garment_id):
    garment,seg,image,mask=measurement_store.context(garment_id)
    measured=measurement_store.require_confirmation(garment_id)
    if garment.get('status')=='upcycled':raise ValueError('Undo completion before changing damage review')
    metadata,masks,raw=damage.predict(local_store.file_path(garment['image_url']),mask)
    identifier=str(uuid4());content=damage.asset_bytes(image,masks,raw)
    document=dict(**metadata,id=identifier,garment_id=garment_id,created_at=local_store.now(),
        segmentation_confirmation_id=seg['id'],measurement_confirmation_id=measured['id'],
        mask_urls={},**segmentation_store.assets(garment_id,identifier,content))
    document['mask_urls']={name:document['damage_'+name+'_url'] for name in masks}
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if current.get('measurement_confirmation_id')!=measured['id'] or current.get('segmentation_confirmation_id')!=seg['id'] or current.get('status')=='upcycled':raise ValueError('Upstream review changed; reload')
        db.execute('INSERT INTO damage_predictions VALUES (?,?,?)',(identifier,garment_id,json.dumps(document,allow_nan=False)))
        current.update(damage_prediction_id=identifier,damage_confirmation_id=None,computed_panels=None,area_summary=None,selected_product=None,ai_mockup_path=None)
        current.setdefault('damage_original_id',identifier);segmentation_store.update_document(db,current)
    return state(garment_id)


def stored_masks(document,garment_mask):
    return damage.decode({name:base64.b64encode(local_store.download_garment_image(url)).decode() for name,url in document['mask_urls'].items()},garment_mask)


def calculate(garment_id,prediction_id,masks=None,clearance_cm=.5,**_):
    garment,seg,image,mask=measurement_store.context(garment_id)
    measured=measurement_store.require_confirmation(garment_id);value=state(garment_id)
    prediction=value['prediction']
    if not prediction or prediction['id']!=prediction_id:raise ValueError('Damage prediction changed; reload')
    class_masks=stored_masks(prediction,mask) if masks is None else damage.decode(masks,mask)
    result,combined,excluded,usable=damage.calculate(mask,class_masks,measured,seg['category'],clearance_cm)
    return result,class_masks,image,excluded,usable,measured,seg


def preview(garment_id,**payload):
    return calculate(garment_id,**payload)[0]


def confirm(garment_id,prediction_id,masks=None,clearance_cm=.5,review_acknowledged=False,expected_confirmation_id=None):
    if not review_acknowledged:raise ValueError('Explicitly confirm damage inspection, including a no-damage result')
    result,class_masks,image,excluded,usable,measured,seg=calculate(garment_id,prediction_id,masks,clearance_cm)
    from PIL import Image
    from app.services.segmentation import png
    identifier=str(uuid4());content=damage.asset_bytes(image,class_masks)
    content.update(damage_excluded=png(Image.fromarray(excluded.astype('uint8')*255)),usable=png(Image.fromarray(usable.astype('uint8')*255)))
    document=dict(id=identifier,garment_id=garment_id,prediction_id=prediction_id,confirmed_at=local_store.now(),
        segmentation_confirmation_id=seg['id'],measurement_confirmation_id=measured['id'],review_acknowledged=True,
        usable=result,mask_urls={},**segmentation_store.assets(garment_id,identifier,content))
    document['mask_urls']={name:document['damage_'+name+'_url'] for name in class_masks}
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if (current.get('damage_prediction_id')!=prediction_id or current.get('damage_confirmation_id')!=expected_confirmation_id or
            current.get('measurement_confirmation_id')!=measured['id'] or current.get('segmentation_confirmation_id')!=seg['id'] or current.get('status')=='upcycled'):
            raise ValueError('Damage or upstream review changed; reload before saving')
        db.execute('INSERT INTO damage_confirmations VALUES (?,?,?)',(identifier,garment_id,json.dumps(document,allow_nan=False)))
        current.update(damage_confirmation_id=identifier,computed_panels=None,area_summary=None,selected_product=None,ai_mockup_path=None)
        segmentation_store.update_document(db,current)
    return state(garment_id)


def require_confirmation(garment_id):
    value=state(garment_id)
    if not value['confirmed']:raise ValueError('Inspect and confirm damage review before continuing')
    return value['confirmed']


def source_panels(garment_id):
    confirmed=require_confirmation(garment_id);measured=measurement_store.require_confirmation(garment_id)
    modified={**measured,'measurements':{**measured['measurements'],'parts':confirmed['usable']['parts']}}
    panels=measurements.source_panels(modified)
    for panel in panels:
        panel['damage_confirmation_id']=confirmed['id'];panel['notes']='Visible usable region after confirmed damage and clearance. Verify actual fabric before cutting.'
    return panels
