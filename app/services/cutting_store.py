"""Immutable cutting previews bound to selection, source and all review revisions."""
import json
from uuid import uuid4
from app.services import (local_store,segmentation_store,panel_store,fabric_store,product_blueprint,
                          recommendations,cutting_geometry,product_mockup,segmentation)

VERSION=2


def signature(garment):
    selected=garment.get('selected_product') or {}
    template=next((p for p in recommendations.CATALOGUE if p['id']==selected.get('id')),None)
    return recommendations.fingerprint(dict(version=VERSION,
        parents={key:garment.get(key) for key in ('segmentation_confirmation_id','measurement_confirmation_id',
            'damage_confirmation_id','fabric_confirmation_id','panel_confirmation_id')},
        selected=garment.get('selected_product'),panels=garment.get('computed_panels'),source_image=garment.get('image_url'),
        product_template=template,mockup_template=product_mockup.SCENES.get(selected.get('id'))))


def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS cutting_previews (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL)')


def state(garment_id):
    garment=segmentation_store.project(garment_id)
    with local_store.connection() as db:
        schema(db);record=segmentation_store.record(db,'cutting_previews',garment.get('cutting_preview_id'),garment_id)
    valid=record and record['signature']==signature(garment)
    return dict(garment_id=garment_id,preview=record if valid else None,requires_generation=not bool(valid),
                confirmed=bool(valid and garment.get('cutting_confirmed_id')==record['id']))


def generate(garment_id,placements=None,alternate=False,expected_preview_id=None):
    garment,seg,image,mask,measured,damage,usable=panel_store.context(garment_id)
    confirmed=panel_store.require_confirmation(garment_id);fabric_store.require_confirmation(garment_id)
    if garment.get('status')=='upcycled':raise ValueError('Undo completion before changing the cutting layout')
    product=product_blueprint.blueprint(garment)
    visible=state(garment_id)['preview']
    if visible and visible['id']!=expected_preview_id:
        raise ValueError('Cutting preview changed; reload before saving')
    original=product['layout']
    if placements is None and alternate:
        original=recommendations.pack(garment['computed_panels'],product['pieces'],reverse=True)
        if original is None:raise ValueError('No alternative layout found; the current layout is preserved')
    stocks=cutting_geometry.sources(confirmed,image,mask,measured)
    if placements is not None:
        rows={}
        for p in placements:rows.setdefault(p['stock_id'],[]).append(p)
        original=[dict(id=key,placements=value) for key,value in rows.items()]
    layout=cutting_geometry.validate(original,product,stocks)
    patches,details,overlay=cutting_geometry.extract(image,usable,stocks,layout)
    mockup,components,mapping=product_mockup.render(product['id'],patches)
    blank,_,_=product_mockup.render(product['id'],patches,blank=True)
    identifier=str(uuid4())
    assets={d['patch_key']:segmentation.png(patches[d['piece_id']]) for d in details}
    assets.update(overlay=segmentation.png(overlay),patch_sheet=segmentation.png(cutting_geometry.patch_sheet(patches,product)),
                  mockup=segmentation.png(mockup),blank_mockup=segmentation.png(blank))
    assets.update({name:segmentation.png(value) for name,value in components.items()})
    urls=segmentation_store.assets(garment_id,identifier,assets)
    for d in details:d['image_url']=urls[d['patch_key']+'_url']
    measurement=measured['measurements'];mode=measurement['mode']
    document=dict(id=identifier,garment_id=garment_id,signature=signature(garment),created_at=local_store.now(),
        original_preview_id=(visible.get('original_preview_id',visible['id']) if visible else identifier),
        source='user_adjusted' if placements is not None else 'alternate_packing' if alternate else 'verified_sprint5_placements',
        product_id=product['id'],product_name=product['name'],layout=layout,patches=details,mapping=mapping,
        available_stocks=[dict(id=s['id'],name=s['name'],width_cm=s['width_cm'],height_cm=s['height_cm']) for s in stocks.values()],
        measurement_mode=mode,measurement_basis=measurement['basis'],
        full_size_patterns=bool(mode=='accurate' and measurement.get('calibration',{}).get('plane_confirmed')),
        scale_note='Approximate size-based estimate; not a physically verified cutting pattern.' if mode=='quick' else
                   'Calibrated planar scale; verify print square and flat fabric.' if mode=='accurate' else
                   'Manual dimensions with estimated local geometry; verify all cutting dimensions.',
        calibration=measurement.get('calibration'),reviewed=False,illustrative=True,
        note='Illustrative product preview. Actual extracted visible fabric only; seam matching, grain and sewing fit need review.',
        assets=urls,expected_previous_id=garment.get('cutting_preview_id'))
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if signature(current)!=signature(garment) or current.get('cutting_preview_id')!=garment.get('cutting_preview_id'):
            raise ValueError('Source, selection or layout changed while rendering; reload')
        db.execute('INSERT INTO cutting_previews VALUES (?,?,?)',(identifier,garment_id,json.dumps(document,allow_nan=False)))
        current['cutting_preview_id']=identifier;segmentation_store.update_document(db,current)
    return state(garment_id)


def photo_overlay(garment_id, preview_id):
    garment = segmentation_store.project(garment_id)
    review = state(garment_id)['preview']
    if not review or review['id'] != preview_id:
        raise ValueError('Cutting preview changed; reopen the current layout')
    from PIL import Image
    from io import BytesIO
    original = local_store.download_garment_image(garment['image_url'])
    with Image.open(BytesIO(original)) as photo:
        return segmentation.png(cutting_geometry.photo_map(photo, review['patches']))


def confirm(garment_id,identifier):
    value=state(garment_id);record=value['preview']
    if not record or record['id']!=identifier:raise ValueError('Generate and review the current cutting preview first')
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if current.get('cutting_preview_id')!=identifier or signature(current)!=record['signature']:
            raise ValueError('Cutting preview changed; reload')
        # Confirmation is a separate project field, preserving immutable preview data.
        current['cutting_confirmed_id']=identifier;segmentation_store.update_document(db,current)
    return state(garment_id)


def pdf(garment_id,paper):
    from app.services import stitching_store
    garment=segmentation_store.project(garment_id);value=state(garment_id);record=value['preview']
    if not record or garment.get('cutting_confirmed_id')!=record['id']:raise ValueError('Review and confirm the cutting preview before exporting')
    data=product_blueprint.blueprint(garment);data['layout']=record['layout']
    seg=segmentation_store.require_confirmation(garment_id)
    panels=panel_store.require_confirmation(garment_id)
    download=local_store.download_garment_image
    data.update(measurement_note=record['scale_note'],measurement_mode=record['measurement_mode'],
        full_size_patterns=record['full_size_patterns'], project_report={
            'name':garment.get('project_name') or data['name']+' project',
            'original':download(garment['image_url']),
            'segmentation':download(seg['cutout_url']),
            'source_panels':[(panel,download(panel['texture_url'])) for panel in panels['panels']],
            'target_pieces':[(patch,download(patch['image_url'])) for patch in record['patches']],
            'mapping':photo_overlay(garment_id,record['id']),
            'mockup':download(record['assets']['mockup_url']),
            'guide':stitching_store.stored(garment_id),
        })
    raw=product_blueprint.pattern_pdf(data,paper)
    current=segmentation_store.project(garment_id)
    if signature(current)!=record['signature'] or current.get('cutting_confirmed_id')!=record['id'] or current.get('cutting_preview_id')!=record['id']:
        raise ValueError('Source or cutting review changed during export; reload')
    return raw
