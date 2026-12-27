"""Owned, revision-bound hybrid panel proposals and immutable user corrections."""
import base64
import json
from uuid import uuid4
from app.services import (damage_store, hybrid_panels, local_store, measurement_store,
                          panel_geometry, segmentation, segmentation_store)


def schema(db):
    for name in ('panel_predictions', 'panel_confirmations'):
        db.execute(f'CREATE TABLE IF NOT EXISTS {name} (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL)')


def context(garment_id):
    garment, seg, image, mask = measurement_store.context(garment_id)
    measured = measurement_store.require_confirmation(garment_id)
    damage = damage_store.require_confirmation(garment_id)
    usable = segmentation.decode_mask(base64.b64encode(local_store.download_garment_image(damage['usable_url'])).decode(), image.size, allow_empty=True)
    return garment, seg, image, mask, measured, damage, usable


def parents(garment):
    return {key: garment.get(key) for key in ('segmentation_confirmation_id', 'measurement_confirmation_id', 'damage_confirmation_id')}


def state(garment_id):
    garment = segmentation_store.project(garment_id)
    with local_store.connection() as db:
        schema(db)
        prediction = segmentation_store.record(db, 'panel_predictions', garment.get('panel_prediction_id'), garment_id)
        confirmed = segmentation_store.record(db, 'panel_confirmations', garment.get('panel_confirmation_id'), garment_id)
    valid = lambda record: record and record['parents'] == parents(garment) and record.get('template_version') == hybrid_panels.VERSION
    if not valid(prediction): prediction = confirmed = None
    if not valid(confirmed) or not prediction or confirmed['prediction_id'] != prediction['id']: confirmed = None
    return dict(garment_id=garment_id, prediction=prediction, confirmed=confirmed, requires_confirmation=confirmed is None)


def save_document(garment_id, masks, labels, metadata, source, expected_parents, prediction_id=None, expected_confirmation_id=None):
    garment, seg, image, mask, measured, damage, usable = context(garment_id)
    if parents(garment) != expected_parents: raise ValueError('Upstream review changed; reload panels')
    if garment.get('status') == 'upcycled': raise ValueError('Undo completion before changing panels')
    hybrid_panels.validate(masks, usable, dict(hybrid_panels.TEMPLATES[seg['category']]))
    if set(labels) != set(masks) or any(not isinstance(s, str) or not s.strip() or len(s) > 80 for s in labels.values()):
        raise ValueError('Provide a nonempty label of at most 80 characters for every part')
    labels = {key: value.strip() for key, value in labels.items()}
    panels, assets = hybrid_panels.describe(image, mask, masks, labels, measured, seg['category'])
    identifier = str(uuid4()); urls = segmentation_store.assets(garment_id, identifier, assets)
    for panel in panels:
        panel.update(texture_url=urls['texture_'+panel['id']+'_url'], damage_confirmation_id=damage['id'])
    document = dict(id=identifier, garment_id=garment_id, created_at=local_store.now(), parents=parents(garment),
        template_version=hybrid_panels.VERSION, category=seg['category'], labels=labels, metadata=metadata,
        panels=panels, mask_urls={key:urls['part_'+key+'_url'] for key in masks},
        usable_url=damage['usable_url'], excluded_url=damage['damage_excluded_url'],
        original_image_url=local_store.create_signed_url(garment['image_url']), source=source)
    table = 'panel_predictions' if source == 'template' else 'panel_confirmations'
    if prediction_id: document['prediction_id'] = prediction_id
    with local_store.connection() as db:
        schema(db); db.execute('BEGIN IMMEDIATE'); current = segmentation_store.locked_project(db, garment_id)
        if parents(current) != parents(garment) or current.get('status') == 'upcycled': raise ValueError('Upstream review changed; reload panels')
        if source != 'template' and (current.get('panel_prediction_id') != prediction_id or current.get('panel_confirmation_id') != expected_confirmation_id):
            raise ValueError('Panel review changed; reload before saving')
        if source == 'template' and (current.get('panel_prediction_id') != garment.get('panel_prediction_id') or current.get('panel_confirmation_id') != garment.get('panel_confirmation_id')):
            raise ValueError('Panel review changed; reload before regenerating')
        db.execute(f'INSERT INTO {table} VALUES (?,?,?)', (identifier, garment_id, json.dumps(document, allow_nan=False)))
        if source == 'template': current.update(panel_prediction_id=identifier, panel_confirmation_id=None)
        else: current['panel_confirmation_id'] = identifier
        current.update(computed_panels=panels, area_summary=panel_geometry.summarize_area(panels), selected_product=None, ai_mockup_path=None)
        segmentation_store.update_document(db, current)
    return state(garment_id)


def predict(garment_id, regenerate=False):
    current = state(garment_id)
    if current['prediction'] and not regenerate: return current
    garment, seg, image, mask, measured, damage, usable = context(garment_id)
    masks, metadata = hybrid_panels.partition(mask, measured['points'], seg['category'])
    masks = {key: part & usable for key, part in masks.items()}
    return save_document(garment_id, masks, dict(hybrid_panels.TEMPLATES[seg['category']]), metadata, 'template', parents(garment))


def confirm(garment_id, prediction_id, masks=None, labels=None, review_acknowledged=False, expected_confirmation_id=None):
    if not review_acknowledged: raise ValueError('Review and explicitly confirm the garment parts')
    current = state(garment_id); prediction = current['prediction']
    if not prediction or prediction['id'] != prediction_id: raise ValueError('Panel proposal changed; reload')
    record = current['confirmed'] or prediction
    *_, usable = context(garment_id)
    encoded = masks if masks is not None else {key:base64.b64encode(local_store.download_garment_image(url)).decode() for key,url in record['mask_urls'].items()}
    decoded = {key:segmentation.decode_mask(value, (usable.shape[1], usable.shape[0]), allow_empty=True) for key,value in encoded.items()}
    return save_document(garment_id, decoded, labels if labels is not None else record['labels'], prediction['metadata'],
        'user_confirmed', prediction['parents'], prediction_id, expected_confirmation_id)


def source_panels(garment_id):
    value = predict(garment_id)
    record = value['confirmed'] or value['prediction']; panels = record['panels']
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE'); current = segmentation_store.locked_project(db, garment_id)
        if parents(current) != record['parents'] or current.get('panel_prediction_id') != value['prediction']['id'] or current.get('panel_confirmation_id') != (value['confirmed']['id'] if value['confirmed'] else None):
            raise ValueError('Panel review changed; reload before generating')
        if current.get('computed_panels') != panels:
            current.update(computed_panels=panels, area_summary=panel_geometry.summarize_area(panels), selected_product=None, ai_mockup_path=None)
            segmentation_store.update_document(db,current)
    return panels


def require_confirmation(garment_id):
    confirmed = state(garment_id)['confirmed']
    if not confirmed: raise ValueError('Review and confirm the garment panels before continuing')
    return confirmed


def patterns(garment_id):
    """Read-only presentation assets, isolated from computed_panels and its fingerprint."""
    from uuid import uuid5, NAMESPACE_URL
    from app.services import pattern_view
    garment, seg, image, mask, measured, damage, usable = context(garment_id)
    value, assets = pattern_view.build(image, usable, seg['category'], garment['size_label'], measured)
    revision = json.dumps(dict(parents=parents(garment),version=pattern_view.VERSION),sort_keys=True)
    identifier = str(uuid5(NAMESPACE_URL,garment_id+revision))
    urls = segmentation_store.assets(garment_id,identifier,assets)
    if parents(segmentation_store.project(garment_id)) != parents(garment):
        raise ValueError('Upstream review changed; reload the pattern view')
    for panel in value['panels']: panel['image_url'] = urls['pattern_'+panel['id']+'_url']
    return {**value, 'parents':parents(garment), 'measurement_confirmation_id':measured['id'],
        'preview_url':urls['pattern_sheet_url']}
