"""Independent immutable fabric predictions and explicit human selections."""
import hashlib
import json
from uuid import uuid4
from app.services import fabric,local_store,segmentation_store


def schema(db):
    for table in ('fabric_predictions','fabric_confirmations'):
        db.execute(f'CREATE TABLE IF NOT EXISTS {table} (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL)')


def source_hash(garment):
    return hashlib.sha256(local_store.download_garment_image(garment['image_url'])).hexdigest()


def state(garment_id):
    garment=segmentation_store.project(garment_id);digest=source_hash(garment)
    with local_store.connection() as db:
        schema(db)
        prediction=segmentation_store.record(db,'fabric_predictions',garment.get('fabric_prediction_id'),garment_id)
        confirmed=segmentation_store.record(db,'fabric_confirmations',garment.get('fabric_confirmation_id'),garment_id)
    if prediction and prediction['source_sha256']!=digest:prediction=confirmed=None
    if confirmed and (not prediction or confirmed['source_sha256']!=digest or confirmed['prediction_id']!=prediction['id']):confirmed=None
    return dict(garment_id=garment_id,prediction=prediction,confirmed=confirmed,classes=list(fabric.CLASSES),
        original_image_url=local_store.create_signed_url(garment['image_url']),requires_confirmation=confirmed is None)


def predict(garment_id):
    garment=segmentation_store.project(garment_id)
    if garment.get('status')=='upcycled':raise ValueError('Undo completion before changing fabric review')
    digest=source_hash(garment);document=fabric.predict(local_store.file_path(garment['image_url']))
    document.update(id=str(uuid4()),garment_id=garment_id,source_sha256=digest,created_at=local_store.now(),
        classifier_sha256=fabric.CONFIG['classifier_sha256'])
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if current['image_url']!=garment['image_url'] or current.get('status')=='upcycled':raise ValueError('Project changed; reload')
        db.execute('INSERT INTO fabric_predictions VALUES (?,?,?)',(document['id'],garment_id,json.dumps(document,allow_nan=False)))
        current.update(fabric_prediction_id=document['id'],fabric_confirmation_id=None,confirmed_fabric=None,selected_product=None)
        current.setdefault('fabric_original_id',document['id']);segmentation_store.update_document(db,current)
    return state(garment_id)


def confirm(garment_id,prediction_id,selection,review_acknowledged=False,expected_confirmation_id=None):
    if selection not in (*fabric.CLASSES,'unknown'):raise ValueError('Choose a supported fabric or uncertain / unknown')
    if not review_acknowledged:raise ValueError('Confirm that fabric appearance was reviewed')
    value=state(garment_id);prediction=value['prediction']
    if not prediction or prediction['id']!=prediction_id:raise ValueError('Fabric prediction changed; reload')
    top=prediction['top_three'][0]['fabric'] if prediction['top_three'] else None
    document=dict(id=str(uuid4()),garment_id=garment_id,prediction_id=prediction_id,source_sha256=prediction['source_sha256'],
        selection=selection,status='unknown' if selection=='unknown' else 'confirmed',fabric=None if selection=='unknown' else selection,
        corrected=selection!=top,review_acknowledged=True,composition_verified=False,confirmed_at=local_store.now())
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if (current.get('fabric_prediction_id')!=prediction_id or current.get('fabric_confirmation_id')!=expected_confirmation_id
            or current.get('status')=='upcycled' or source_hash(current)!=prediction['source_sha256']):raise ValueError('Fabric or project changed; reload before confirming')
        db.execute('INSERT INTO fabric_confirmations VALUES (?,?,?)',(document['id'],garment_id,json.dumps(document,allow_nan=False)))
        current.update(fabric_confirmation_id=document['id'],confirmed_fabric={k:document[k] for k in ('fabric','status','composition_verified')},selected_product=None)
        segmentation_store.update_document(db,current)
    return state(garment_id)


def require_confirmation(garment_id):
    value=state(garment_id)
    if not value['confirmed']:raise ValueError('Confirm a fabric appearance estimate or mark uncertain / unknown before continuing')
    return value['confirmed']
