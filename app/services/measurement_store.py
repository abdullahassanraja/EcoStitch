"""Immutable landmark predictions and measurement confirmations tied to a segmentation revision."""
import base64
import json
from uuid import uuid4
from app.services import landmarks, local_store, measurements, segmentation, segmentation_store
from app.services.panel_generator import SIZE_SCALE_FACTORS


def schema(db):
    for name in ('measurement_predictions','measurement_confirmations'):
        db.execute(f'CREATE TABLE IF NOT EXISTS {name} (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL)')


def context(garment_id):
    garment=segmentation_store.project(garment_id)
    confirmed=segmentation_store.require_confirmation(garment_id)
    photo=segmentation.read_image(local_store.download_garment_image(garment['image_url']))
    mask=segmentation.decode_mask(base64.b64encode(local_store.download_garment_image(confirmed['mask_url'])).decode(),photo.size)
    return garment,confirmed,photo,mask


def state(garment_id):
    garment=segmentation_store.project(garment_id)
    seg_id=garment.get('segmentation_confirmation_id')
    with local_store.connection() as db:
        schema(db)
        prediction=segmentation_store.record(db,'measurement_predictions',garment.get('measurement_prediction_id'),garment_id)
        confirmed=segmentation_store.record(db,'measurement_confirmations',garment.get('measurement_confirmation_id'),garment_id)
    if garment.get('segmentation_state')!='confirmed' or not seg_id:
        prediction=confirmed=None
    if prediction and prediction['segmentation_confirmation_id']!=seg_id:prediction=confirmed=None
    if confirmed and (confirmed['segmentation_confirmation_id']!=seg_id or not prediction or confirmed['prediction_id']!=prediction['id']):confirmed=None
    return dict(garment_id=garment_id,segmentation_confirmation_id=seg_id,prediction=prediction,confirmed=confirmed,
        size_label=garment['size_label'], available_sizes=list(SIZE_SCALE_FACTORS),
        original_image_url=local_store.create_signed_url(garment['image_url']),
        requires_confirmation=confirmed is None)


def predict(garment_id):
    garment,seg,photo,mask=context(garment_id)
    if garment.get('status')=='upcycled':raise ValueError('Undo completion before changing measurements')
    prediction=landmarks.predict(local_store.file_path(garment['image_url']),mask,seg['category'])
    prediction.update(id=str(uuid4()),garment_id=garment_id,segmentation_confirmation_id=seg['id'],
        category=seg['category'],created_at=local_store.now(),source_sha256=seg['source_sha256'])
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if current.get('segmentation_confirmation_id')!=seg['id'] or current.get('status')=='upcycled':raise ValueError('Segmentation changed; reload')
        db.execute('INSERT INTO measurement_predictions VALUES (?,?,?)',(prediction['id'],garment_id,json.dumps(prediction,allow_nan=False)))
        current.update(measurement_prediction_id=prediction['id'],measurement_confirmation_id=None,
            damage_prediction_id=None,damage_confirmation_id=None,computed_panels=None,area_summary=None,selected_product=None,ai_mockup_path=None)
        current.setdefault('measurement_original_id',prediction['id'])
        segmentation_store.update_document(db,current)
    return state(garment_id)


def calculate(garment_id,prediction_id,points,mode='quick',manual=None,plane_confirmed=False,size_label=None,**_):
    garment,seg,photo,mask=context(garment_id);current=state(garment_id);prediction=current['prediction']
    if not prediction or prediction['id']!=prediction_id:raise ValueError('Landmark prediction changed; reload')
    points=landmarks.validate_points(points,prediction['points'],mask)
    size = (size_label.strip().upper() if size_label is not None else garment['size_label']) if mode == 'quick' else garment['size_label']
    result=measurements.calculate(photo,mask,points,seg['category'],garment['garment_type'],size,mode,manual,plane_confirmed)
    return dict(points=points,measurements=result)


def confirm(garment_id,prediction_id,points,mode='quick',manual=None,plane_confirmed=False,expected_confirmation_id=None,size_label=None):
    result=calculate(garment_id,prediction_id,points,mode,manual,plane_confirmed,size_label=size_label)
    before=state(garment_id);identifier=str(uuid4())
    document=dict(**result,id=identifier,garment_id=garment_id,prediction_id=prediction_id,
        segmentation_confirmation_id=before['segmentation_confirmation_id'],confirmed_at=local_store.now())
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if (current.get('measurement_prediction_id')!=prediction_id or current.get('measurement_confirmation_id')!=expected_confirmation_id
            or current.get('segmentation_confirmation_id')!=before['segmentation_confirmation_id'] or current.get('status')=='upcycled'):
            raise ValueError('Measurements or segmentation changed; reload before confirming')
        db.execute('INSERT INTO measurement_confirmations VALUES (?,?,?)',(identifier,garment_id,json.dumps(document,allow_nan=False)))
        current.update(measurement_confirmation_id=identifier,damage_prediction_id=None,damage_confirmation_id=None,computed_panels=None,area_summary=None,selected_product=None,ai_mockup_path=None)
        if mode == 'quick':
            current['size_label'] = result['measurements']['calibration']['template_size']
        segmentation_store.update_document(db,current)
    return state(garment_id)


def require_confirmation(garment_id):
    value=state(garment_id)
    if not value['confirmed']:raise ValueError('Review and confirm landmarks and measurements before continuing')
    return value['confirmed']
