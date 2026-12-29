"""Owned validated guide cache; no local LLM call on read or navigation."""
import json
from time import perf_counter
from uuid import uuid4
from app.services import (segmentation_store,local_store,cutting_store,recommendations,
                          stitching_guides as guides,stitching_llm,runtime_memory)
from app.services.product_library import CATALOGUE


def context(garment_id):
    garment=segmentation_store.project(garment_id);cutting=cutting_store.state(garment_id)
    if not cutting['confirmed']:raise ValueError('Confirm the current cutting layout before opening stitching guides')
    selected=garment.get('selected_product') or {}
    product=next((p for p in CATALOGUE if p['id']==selected.get('id')),None)
    if product is None:raise ValueError('Choose a supported active product')
    record=cutting['preview'];recipe=guides.recipe_for(product);locked=guides.facts(garment,record,product)
    tips=guides.tips_for(product['family'],locked['fabric'])
    signature=recommendations.fingerprint(dict(cutting=record['id'],source=record['signature'],
        knowledge=guides.KNOWLEDGE,locked=locked,model_config=stitching_llm.CONFIG))
    return garment,record,recipe,locked,tips,signature


def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS stitching_guides (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), signature TEXT NOT NULL, document TEXT NOT NULL)')


def stored(garment_id):
    _,cutting,recipe,locked,tips,_=context(garment_id)
    return guides.render(locked,recipe,tips,guides.stored_choice(recipe,tips),cutting['scale_note'])


def state(garment_id):
    garment,cutting,recipe,locked,tips,signature=context(garment_id)
    with local_store.connection() as db:
        schema(db);record=segmentation_store.record(db,'stitching_guides',garment.get('stitching_guide_id'),garment_id)
    if not record or record['signature']!=signature:record=None
    if record:
        try:record['guide']=guides.render(locked,recipe,tips,record['choice'],cutting['scale_note'])
        except (ValueError,TypeError,KeyError):record=None
    return dict(garment_id=garment_id,guide=record,requires_request=record is None,setup=stitching_llm.SETUP)


def generate(garment_id,personalize=False):
    started=perf_counter();memory_before=runtime_memory.snapshot()
    garment,cutting,recipe,locked,tips,signature=context(garment_id)
    with local_store.connection() as db:
        schema(db)
        rows=db.execute('SELECT document FROM stitching_guides WHERE garment_id=? AND signature=? ORDER BY rowid DESC',(garment_id,signature)).fetchall()
    desired='qwen3_reviewed_selection' if personalize else 'stored'
    cached=None
    for row in rows:
        # Revalidate saved selections against current facts; skip corrupt cache rows.
        try:
            candidate=json.loads(row['document'])
            if candidate.get('method')!=desired:continue
            candidate['guide']=guides.render(locked,recipe,tips,candidate['choice'],cutting['scale_note'])
        except (ValueError,TypeError,KeyError,AttributeError):continue
        cached=candidate;break
    if cached:document=cached
    else:
        choice=None;metrics={};reason=None
        if personalize:
            choice,metrics=stitching_llm.generate(locked,recipe,tips)
            if choice is not None:
                try:guides.validate_choice(choice,recipe,tips)
                except (ValueError,TypeError,KeyError):choice=None;metrics['reason']='invalid_guide_selection'
            reason=metrics.get('reason')
        method='qwen3_reviewed_selection' if choice is not None else 'stored_fallback' if personalize else 'stored'
        if choice is None:choice=guides.stored_choice(recipe,tips)
        document=dict(id=str(uuid4()),garment_id=garment_id,signature=signature,cutting_preview_id=cutting['id'],
            created_at=local_store.now(),method=method,choice=choice,guide=guides.render(locked,recipe,tips,choice,cutting['scale_note']),
            fallback_reason=reason,model_metrics=metrics,
            generation_metrics=dict(latency_ms=round((perf_counter()-started)*1000,2),memory_before=memory_before,memory_after=runtime_memory.snapshot()))
    with local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE');current=segmentation_store.locked_project(db,garment_id)
        if (cutting_store.signature(current)!=cutting['signature'] or current.get('cutting_confirmed_id')!=cutting['id']
            or current.get('cutting_preview_id')!=cutting['id']):raise ValueError('Cutting review or source changed while preparing the guide')
        if not cached:db.execute('INSERT INTO stitching_guides VALUES (?,?,?,?)',(document['id'],garment_id,signature,json.dumps(document,allow_nan=False)))
        current['stitching_guide_id']=document['id'];segmentation_store.update_document(db,current)
    return dict(garment_id=garment_id,guide=document,cached=bool(cached),setup=stitching_llm.SETUP)
