"""Locked product facts plus validated selection of reviewed English wording."""
from copy import deepcopy
import json
from pathlib import Path
from app.services.product_library import CATALOGUE

KNOWLEDGE=json.loads((Path(__file__).resolve().parents[2]/'config/stitching_guides.json').read_text(encoding='utf-8'))


def recipe_for(product):
    recipe=KNOWLEDGE['recipes'].get(product['family'])
    if not recipe:raise ValueError('This product has no reviewed stitching guide')
    panel_ids={'P'+str(i) for i in range(1,len(product['pieces'])+1)}
    if any(not set(s['panels'])<=panel_ids for s in recipe['steps']):raise ValueError('Guide panel mapping requires review')
    return recipe


def tips_for(family,fabric):
    return {key:tip['text'] for key,tip in KNOWLEDGE['tips'].items()
            if ('all' in tip['fabrics'] or fabric in tip['fabrics']) and family in tip.get('families',[family])}


def facts(garment,cutting,product):
    fabric=(garment.get('confirmed_fabric') or {}).get('fabric') or 'unknown'
    panels=[dict(id='P'+str(i),name=p['name'],quantity=p['quantity'],cut_width_cm=p['width_cm'],cut_height_cm=p['height_cm'],
                 nominal_finished_width_cm=p['finished_width_cm'],nominal_finished_height_cm=p['finished_height_cm'],
                 seam_allowance_cm=p['seam_allowance_cm'],edge_finish=p.get('edge_finish','listed_edge_allowance'))
            for i,p in enumerate(product['pieces'],1)]
    layout=[dict(piece_id=p['piece_id'],source_region=s['id'],x_cm=p['x_cm'],y_cm=p['y_cm'],
                 width_cm=p['width_cm'],height_cm=p['height_cm'],rotated=p['rotated']) for s in cutting['layout'] for p in s['placements']]
    expected={f'{i}:{q}' for i,p in enumerate(product['pieces'],1) for q in range(1,p['quantity']+1)}
    if {p['piece_id'] for p in layout}!=expected or len(layout)!=len(expected):raise ValueError('Confirmed cutting quantities do not match the product')
    return dict(garment=garment['garment_type'],fabric=fabric,product=product['id'],product_name=product['name'],
                product_size=product['size_label'],panels=panels,supplies=product.get('additional_supplies',product['extras']),
                confirmed_cutting_layout=layout,measurement_basis=cutting['measurement_basis'])


def validate_choice(choice,recipe,tips):
    if not isinstance(choice,dict) or set(choice)!={'steps','tip_ids'}:raise ValueError('Unexpected guide output fields')
    steps=choice['steps'];tip_ids=choice['tip_ids']
    if not isinstance(steps,list) or len(steps)!=len(recipe['steps']):raise ValueError('Incomplete assembly sequence')
    for value,original in zip(steps,recipe['steps']):
        if not isinstance(value,dict) or set(value)!={'id','variant'} or value['id']!=original['id'] or not isinstance(value['variant'],str) or value['variant'] not in original['variants']:
            raise ValueError('Changed assembly order or unreviewed wording')
    if not isinstance(tip_ids,list) or not all(type(t) is str for t in tip_ids) or not tip_ids or len(tip_ids)!=len(set(tip_ids)) or not set(tip_ids)<=set(tips):
        raise ValueError('Unreviewed or unsuitable fabric tips')
    # Required care and product limitations cannot be dropped by the model.
    required=set(tips)
    if not required<=set(tip_ids):raise ValueError('Required material/strength limitations omitted')
    return choice


def stored_choice(recipe,tips):
    return dict(steps=[dict(id=s['id'],variant='beginner') for s in recipe['steps']],tip_ids=list(tips))


def render(locked,recipe,tips,choice,scale_note):
    validate_choice(choice,recipe,tips)
    steps=[dict(id=s['id'],number=i,title=s['title'],panels=s['panels'],instruction=s['variants'][pick['variant']])
           for i,(s,pick) in enumerate(zip(recipe['steps'],choice['steps']),1)]
    return dict(language='en',title=locked['product_name']+' · '+locked['product_size'],locked_project=deepcopy(locked),
        materials=deepcopy(locked['supplies']),tools=recipe['tools'],preparation=recipe['preparation'],steps=steps,
        fabric_tips=[tips[t] for t in choice['tip_ids']],limitations=[scale_note]+KNOWLEDGE['limitations'],
        review_status=recipe['review_status'],physical_sewing_validated=False)
