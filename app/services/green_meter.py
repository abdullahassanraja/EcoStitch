"""Completion events, not uploads, contribute to the local Green Meter."""
import json
from app.services import local_store
from app.services.recommendations import fingerprint, PLANNING_IDS

# Editable project defaults, not measured garment weights or lifecycle factors.
# Jeans=2 kg follows the supplied SRS BR-11 example. Users can report their own weight.
DEFAULT_WEIGHTS={'t_shirt':.2,'sweater':.5,'pants':.6,'jeans':2.0,'maxi_dress':.4}


def summary():
    with local_store.connection() as db:
        weights={r['garment_type']:r['weight_kg'] for r in db.execute('SELECT * FROM garment_weights')}
        from app.services.auth_service import actor
        if actor.get():
            rows=db.execute("SELECT e.document FROM green_events e JOIN garments g ON g.id=e.garment_id WHERE json_extract(g.document,'$.user_id')=? ORDER BY e.created_at DESC",(actor.get(),)).fetchall()
        else:rows=db.execute('SELECT document FROM green_events ORDER BY created_at DESC').fetchall()
    events=[json.loads(row['document']) for row in rows]
    return {'total_kg':round(sum(e['weight_kg'] for e in events),3),'completed_upcycles':len(events),
        'estimated_events':sum(e['weight_basis']=='seeded_estimate' for e in events),
        'weights_kg':weights,'events':events[:50],
        'method':'One contribution per completed source garment. Default weights are editable project estimates; a reported garment weight overrides the default.'}


def complete(garment_id,weight_kg=None):
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT document FROM garments WHERE id=?',(garment_id,)).fetchone()
        from app.services.auth_service import visible
        if not row or not visible(json.loads(row['document'])):raise LookupError('Garment not found')
        garment=json.loads(row['document'])
        selected=garment.get('selected_product')
        if selected and (selected.get('preview_only') or selected.get('id') in PLANNING_IDS):
            raise ValueError('Prototype plans require pattern and fit review before completion')
        if not selected:raise ValueError('Choose a recommended product before completing the upcycle')
        if selected['source_fingerprint']!=fingerprint(garment['computed_panels']):
            raise ValueError('Source panels changed; choose a product again')
        existing=db.execute('SELECT document FROM green_events WHERE garment_id=?',(garment_id,)).fetchone()
        if existing and weight_kg is None:
            return json.loads(existing['document'])
        default=db.execute('SELECT weight_kg FROM garment_weights WHERE garment_type=?',(garment['garment_type'],)).fetchone()
        weight=weight_kg if weight_kg is not None else default['weight_kg']
        event={'garment_id':garment_id,'garment_type':garment['garment_type'],'product_name':selected['name'],
            'weight_kg':weight,'weight_basis':'user_reported' if weight_kg is not None else 'seeded_estimate',
            'created_at':json.loads(existing['document'])['created_at'] if existing else local_store.now()}
        db.execute('INSERT INTO green_events VALUES (?,?,?,?,?,?) ON CONFLICT(garment_id) DO UPDATE SET weight_kg=excluded.weight_kg,weight_basis=excluded.weight_basis,document=excluded.document',
            (garment_id,weight,event['weight_basis'],json.dumps(event),event['created_at'],1))
        garment.update(status='upcycled',completed_at=event['created_at'],updated_at=local_store.now())
        db.execute('UPDATE garments SET document=?,updated_at=? WHERE id=?',(json.dumps(garment),garment['updated_at'],garment_id))
    return event


def undo(garment_id):
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT document FROM garments WHERE id=?',(garment_id,)).fetchone()
        from app.services.auth_service import visible
        if not row or not visible(json.loads(row['document'])):raise LookupError('Garment not found')
        if not db.execute('SELECT 1 FROM green_events WHERE garment_id=?',(garment_id,)).fetchone():
            return
        db.execute('DELETE FROM green_events WHERE garment_id=?',(garment_id,))
        garment=json.loads(row['document']);garment.update(status='preprocessed',completed_at=None,updated_at=local_store.now())
        db.execute('UPDATE garments SET document=?,updated_at=? WHERE id=?',(json.dumps(garment),garment['updated_at'],garment_id))
