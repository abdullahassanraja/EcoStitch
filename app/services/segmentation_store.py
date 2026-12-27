"""Append-only predictions/confirmations with transactional project revision checks."""
import base64
import hashlib
import json
from uuid import uuid4

import numpy as np
from app.services import local_store, segmentation

APP_TYPES = {'short_sleeve_top': 't_shirt', 'long_sleeve_top': 'sweater',
             'trousers': 'pants', 'sleeved_dress': 'maxi_dress', 'sleeveless_dress': 'maxi_dress'}


def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS segmentation_predictions (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS segmentation_confirmations (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), prediction_id TEXT NOT NULL REFERENCES segmentation_predictions(id), document TEXT NOT NULL)')


def project(garment_id):
    garment = local_store.get_garment_by_id(garment_id)
    if not garment:
        raise LookupError('Garment not found')
    return garment


def record(db, table, identifier, garment_id):
    if not identifier: return None
    row = db.execute(f'SELECT document FROM {table} WHERE id=? AND garment_id=?', (identifier, garment_id)).fetchone()
    return json.loads(row['document']) if row else None


def assets(garment_id, identifier, content):
    paths = {}
    for name, raw in content.items():
        path = f'segmentation/{garment_id}/{identifier}/{name}.png'
        local_store.upload_storage_file(path, raw)
        paths[name + '_url'] = local_store.create_signed_url(path)
    return paths


def update_document(db, garment):
    garment['updated_at'] = local_store.now()
    db.execute('UPDATE garments SET document=?,updated_at=? WHERE id=?',
               (json.dumps(garment, allow_nan=False), garment['updated_at'], garment['id']))


def locked_project(db, garment_id):
    from app.services.auth_service import visible
    row = db.execute('SELECT document FROM garments WHERE id=?', (garment_id,)).fetchone()
    garment = json.loads(row['document']) if row else None
    if not garment or not visible(garment):
        raise LookupError('Garment not found')
    return garment


def get_state(garment_id):
    garment = project(garment_id)
    with local_store.connection() as db:
        schema(db)
        original = record(db, 'segmentation_predictions', garment.get('segmentation_original_id'), garment_id)
        current = record(db, 'segmentation_predictions', garment.get('segmentation_prediction_id'), garment_id)
        confirmed = record(db, 'segmentation_confirmations', garment.get('segmentation_confirmation_id'), garment_id)
    return dict(garment_id=garment_id, garment_type=garment['garment_type'], size_label=garment['size_label'],
        original_image_url=local_store.create_signed_url(garment['image_url']),
        state=garment.get('segmentation_state', 'review_required'), original_prediction=original,
        prediction=current, confirmed=confirmed, categories=segmentation.CATEGORIES)


def save_prediction(garment_id, metadata, content, model_mask=None):
    garment = project(garment_id)
    if garment.get('status') == 'upcycled':
        raise ValueError('Undo completion before regenerating segmentation')
    identifier = str(uuid4())
    if model_mask is not None: content = {**content, 'model_mask': model_mask}
    document = {**metadata, 'id': identifier, 'garment_id': garment_id,
                'created_at': local_store.now(), **assets(garment_id, identifier, content)}
    with local_store.connection() as db:
        schema(db); db.execute('BEGIN IMMEDIATE')
        current = locked_project(db, garment_id)
        if current.get('status') == 'upcycled':
            raise ValueError('Undo completion before regenerating segmentation')
        db.execute('INSERT INTO segmentation_predictions VALUES (?,?,?)',
                   (identifier, garment_id, json.dumps(document, allow_nan=False)))
        current.update(segmentation_prediction_id=identifier, segmentation_confirmation_id=None,
            measurement_prediction_id=None, measurement_confirmation_id=None,
            segmentation_state='review_required', status='segmentation_review',
            damage_prediction_id=None,damage_confirmation_id=None,computed_panels=None, area_summary=None, selected_product=None, ai_mockup_path=None)
        current.setdefault('segmentation_original_id', identifier)
        update_document(db, current)
    return get_state(garment_id)


def confirm(garment_id, prediction_id, category, mask_png=None, expected_confirmation_id=None):
    garment = project(garment_id)
    if category not in segmentation.CATEGORIES:
        raise ValueError('Choose a supported category or other')
    state = get_state(garment_id)
    prediction = state['prediction']
    if not prediction or prediction['id'] != prediction_id:
        raise ValueError('Prediction changed; reload the latest segmentation')
    if garment.get('status') == 'upcycled':
        raise ValueError('Undo completion before correcting segmentation')
    image = segmentation.read_image(local_store.download_garment_image(garment['image_url']))
    baseline = local_store.download_garment_image(prediction['mask_url'])
    mask = segmentation.decode_mask(mask_png or base64.b64encode(baseline).decode(), image.size)
    identifier = str(uuid4())
    document = dict(id=identifier, garment_id=garment_id, prediction_id=prediction_id,
        category=category, category_corrected=category != prediction.get('category'),
        mask_edited=not np.array_equal(mask, segmentation.decode_mask(base64.b64encode(baseline).decode(), image.size)),
        confirmed_at=local_store.now(), panels_supported=category in APP_TYPES,
        source_sha256=hashlib.sha256(local_store.download_garment_image(garment['image_url'])).hexdigest(),
        **segmentation.geometry(mask), **assets(garment_id, identifier, segmentation.images(image, mask)))
    with local_store.connection() as db:
        schema(db); db.execute('BEGIN IMMEDIATE')
        current = locked_project(db, garment_id)
        if (current.get('segmentation_prediction_id') != prediction_id or
                current.get('segmentation_confirmation_id') != expected_confirmation_id or
                current.get('status') == 'upcycled'):
            raise ValueError('Segmentation changed; reload before confirming')
        db.execute('INSERT INTO segmentation_confirmations VALUES (?,?,?,?)',
                   (identifier, garment_id, prediction_id, json.dumps(document, allow_nan=False)))
        garment_type = APP_TYPES.get(category, current['garment_type'])
        if category == 'trousers' and current['garment_type'] == 'jeans': garment_type = 'jeans'
        current.update(segmentation_confirmation_id=identifier, segmentation_state='confirmed',
            measurement_prediction_id=None, measurement_confirmation_id=None,
            segmentation_category=category, garment_type=garment_type, status='preprocessed',
            cutout_image_url=document['cutout_url'].removeprefix('/local/files/'),
            damage_prediction_id=None,damage_confirmation_id=None,computed_panels=None, area_summary=None, selected_product=None, ai_mockup_path=None)
        update_document(db, current)
    return get_state(garment_id)


def require_confirmation(garment_id):
    garment = project(garment_id)
    with local_store.connection() as db:
        schema(db)
        confirmation = record(db, 'segmentation_confirmations', garment.get('segmentation_confirmation_id'), garment_id)
    if garment.get('segmentation_state') != 'confirmed' or not confirmation:
        raise ValueError('Confirm the garment category and segmentation mask before continuing')
    if not confirmation['panels_supported']:
        raise ValueError('The confirmed category is unsupported for automatic panel generation')
    return confirmation
