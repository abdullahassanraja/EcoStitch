"""Fail-closed activation rules for the reusable product knowledge base."""
import json
import math
from pathlib import Path

LIBRARY=json.loads((Path(__file__).resolve().parents[2]/'config/product_panels.json').read_text(encoding='utf-8'))


def activation_errors(product):
    errors=[]
    if product.get('status')!='active' or product.get('recommendation_enabled') is not True:
        errors.append('not_active')
    if product.get('prototype'):errors.append('unvalidated_prototype')
    if product.get('validation',{}).get('level')!='geometry_specification_checked':errors.append('validation_missing')
    required={'complete_panel_dimensions','edge_allowances','quantities','white_panel_renderer','conservative_damage_aware_fit'}
    if not required<=set(product.get('validation',{}).get('checks',[])):errors.append('validation_checks_missing')
    if not product.get('fabric_requirements',{}).get('supported_appearances'):errors.append('material_requirements_missing')
    if product.get('stretch_requirements',{}).get('mode')!='not_required':errors.append('stretch_not_verified')
    if not product.get('size_label') or not product.get('difficulty'):errors.append('metadata_missing')
    pieces=product.get('pieces',[])
    if not pieces:errors.append('panels_missing')
    for p in pieces:
        # Only the reviewed rectangular construction path is enabled initially.
        if p.get('shape')!='rectangle':errors.append('shape_not_validated')
        keys=('width_cm','height_cm','finished_width_cm','finished_height_cm','seam_allowance_cm')
        if not all(type(p.get(k)) in (int,float) and math.isfinite(p[k]) and p[k]>0 for k in keys):
            errors.append('invalid_dimensions');continue
        if type(p.get('quantity')) is not int or not 1<=p['quantity']<=100:errors.append('invalid_quantity')
        if not p.get('label') or p.get('seam_allowance_edges')!='all_edges':errors.append('edge_specification_missing')
        for axis in ('width','height'):
            if not math.isclose(p[axis+'_cm'],p['finished_'+axis+'_cm']+2*p['seam_allowance_cm'],abs_tol=.001):
                errors.append('allowance_mismatch')
    return sorted(set(errors))


CATALOGUE=[p for p in LIBRARY['products'] if not activation_errors(p)]
