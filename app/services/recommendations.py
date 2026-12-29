"""Prototype product library and conservative packing into available polygons.

This bounded greedy precheck can miss possible layouts. Positive results cover the
supplied geometry/scale only; actual seams, grain, strength and sewing fit need checking.
"""
import hashlib
import json
import math
from itertools import chain
from app.services import local_store
from app.services.panel_geometry import summarize_area
from app.services.product_library import CATALOGUE, LIBRARY, activation_errors


def piece(name, width, height, quantity=1, rotate=False):
    return {'name':name, 'finished_width_cm':width, 'finished_height_cm':height,
            'seam_allowance_cm':1, 'width_cm':width+2, 'height_cm':height+2,
            'quantity':quantity, 'allow_rotate':rotate}


def products():
    with local_store.connection() as db:
        for product in CATALOGUE:
            db.execute('INSERT INTO product_templates VALUES (?,?) ON CONFLICT(id) DO UPDATE SET document=excluded.document', (product['id'],json.dumps(product)))
        rows = db.execute('SELECT document FROM product_templates ORDER BY id').fetchall()
    active={p['id'] for p in CATALOGUE}
    values=[json.loads(row['document']) for row in rows]
    return [p for p in values if p['id'] in active and not activation_errors(p)]


def fingerprint(panels):
    return hashlib.sha256(json.dumps(panels,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def require_cutting_stock(panels):
    if any(p.get('counted_as_available_fabric') is False for p in panels):
        raise ValueError('Illustrative pattern pieces cannot be used as available cutting fabric')


def _inside(point, polygon):
    x,y = point
    result = False
    for (ax,ay),(bx,by) in zip(polygon,polygon[1:]+polygon[:1]):
        cross = (x-ax)*(by-ay)-(y-ay)*(bx-ax)
        if abs(cross)<1e-7 and min(ax,bx)-1e-7<=x<=max(ax,bx)+1e-7 and min(ay,by)-1e-7<=y<=max(ay,by)+1e-7:
            return True
        if (ay>y)!=(by>y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
            result = not result
    return result


def _edge_in_rect(a,b,x,y,w,h):
    # Clip the polygon edge to the rectangle's open interior. A boundary running
    # through that interior means the rectangle crosses a concavity.
    low,high = 0.0,1.0
    eps=1e-7
    for start,delta,left,right in ((a[0],b[0]-a[0],x+eps,x+w-eps),(a[1],b[1]-a[1],y+eps,y+h-eps)):
        if abs(delta)<eps:
            if not left<start<right:
                return False
        else:
            t1,t2=(left-start)/delta,(right-start)/delta
            low=max(low,min(t1,t2));high=min(high,max(t1,t2))
            if low>=high:
                return False
    return low<high


def contains_rectangle(polygon,x,y,w,h):
    if not all(_inside(p,polygon) for p in ((x,y),(x+w,y),(x+w,y+h),(x,y+h))):
        return False
    return not any(_edge_in_rect(a,b,x,y,w,h) for a,b in zip(polygon,polygon[1:]+polygon[:1]))


def overlaps_hole(holes,x,y,w,h):
    corners=((x,y),(x+w,y),(x+w,y+h),(x,y+h))
    for hole in holes:
        if (any(_inside(p,hole) for p in corners) or any(x<px<x+w and y<py<y+h for px,py in hole)
            or any(_edge_in_rect(a,b,x,y,w,h) for a,b in zip(hole,hole[1:]+hole[:1]))):
            return True
    return False


def pack(panels,pieces,reverse=False,*,bottom_first=False):
    require_cutting_stock(panels)
    stocks=[]
    for panel in panels:
        # Disconnected remnants are separate stocks; never bridge a missing gap.
        for component_index, component in enumerate(panel.get('components', [panel]), 1):
            width,height=component['dimensions_cm']['width'],component['dimensions_cm']['height']
            stock_id = panel['id'] + (f'.C{component_index}' if 'components' in panel else '')
            for index in range(panel.get('quantity',1)):
                stocks.append({'id':f"{stock_id}:{index+1}",'source_id':panel['id'],
                    'name':panel.get('name',panel['id']),
                    'width_cm':width,'height_cm':height,'outline':component['outline'],
                    'polygon':[[u*width,v*height] for u,v in component['outline']],
                    'holes':[[[u*width,v*height] for u,v in hole] for hole in component.get('holes',[])], 'placements':[]})
    targets=[{**p,'piece_id':f'{index+1}:{q+1}','panel_id':f'P{index+1}',
              'mirrored':bool(p.get('mirror_pair') and q%2)} for index,p in enumerate(pieces) for q in range(p['quantity'])]
    targets.sort(key=lambda p: (-p['width_cm']*p['height_cm'],p['piece_id']))
    for target in targets:
        found=False
        for stock in (list(reversed(stocks)) if reverse else stocks):
            orientations=[(target['width_cm'],target['height_cm'],False)]
            if target['allow_rotate'] and target['width_cm']!=target['height_cm']:
                orientations.append((target['height_cm'],target['width_cm'],True))
            for width,height,rotated in orientations:
                if width>stock['width_cm'] or height>stock['height_cm']:
                    continue
                # Integer-centimetre search plus exact edges of already placed pieces.
                xs=sorted(set(range(math.floor(stock['width_cm']-width)+1)) | {round(p['x_cm']+p['width_cm'],6) for p in stock['placements']})
                ys=sorted(set(range(math.floor(stock['height_cm']-height)+1)) | {round(p['y_cm']+p['height_cm'],6) for p in stock['placements']})
                if bottom_first:
                    floor=stock['height_cm']-height
                    ys=sorted({floor,*(max(0.,floor-y) for y in ys),
                        *(p['y_cm']-height for p in stock['placements'] if p['y_cm']>=height)},reverse=True)
                    # Stack from the lower left, reusing a placed piece's left edge.
                    xs=sorted({*xs,*(p['x_cm'] for p in stock['placements'])})
                elif reverse:xs.reverse();ys.reverse()
                aligned = {p['x_cm'] for p in stock['placements']} if bottom_first else set()
                rows = ((x,y) for y in ys for x in xs if x in aligned)
                remaining = ((x,y) for y in ys for x in xs if x not in aligned)
                for x,y in chain(rows,remaining):
                    if x+width>stock['width_cm']+1e-7 or y+height>stock['height_cm']+1e-7:
                        continue
                    if any(x<p['x_cm']+p['width_cm']-1e-7 and x+width>p['x_cm']+1e-7 and y<p['y_cm']+p['height_cm']-1e-7 and y+height>p['y_cm']+1e-7 for p in stock['placements']):
                        continue
                    if contains_rectangle(stock['polygon'],x,y,width,height) and not overlaps_hole(stock['holes'],x,y,width,height):
                        outline=target.get('cut_outline',[[0,0],[1,0],[1,1],[0,1]])
                        if target['mirrored']:outline=[[1-u,v] for u,v in outline]
                        if rotated:outline=[[1-v,u] for u,v in outline]
                        stock['placements'].append({'piece_id':target['piece_id'],'panel_id':target['panel_id'],
                            'name':target['name'],'x_cm':x,'y_cm':y,'width_cm':width,'height_cm':height,
                            'rotated':rotated,'mirrored':target['mirrored'],'cut_outline':outline})
                        found=True;break
                if found:break
            if found:break
        if not found:
            return None
    return [{k:v for k,v in stock.items() if k!='polygon'} for stock in stocks if stock['placements']]


# Conservative category assumptions, not image-based material identification.
COMPATIBILITY = {
    't_shirt': {'zip_pouch', 'drawstring_bag', 'scrunchie', 'patchwork_pouch'},
    'sweater': {'zip_pouch', 'cushion_cover', 'patchwork_pouch'},
    'pants': {p['id'] for p in CATALOGUE},
    'jeans': {p['id'] for p in CATALOGUE} - {'scrunchie'},
    'maxi_dress': {p['id'] for p in CATALOGUE} - {'everyday_tote'},
}


# Drafts can be explored as plans without approving cutting or garment fit.
PLANNING_IDS = {'simple_vest', 'simple_shorts', 'child_shirt'}

# These templates depend on stability and strength, which a fiber label cannot establish.
WOVEN_WOOL_PRODUCTS = {'everyday_tote', 'mini_tote', 'pocket_tote', 'cardholder', 'coaster', 'bookmark', 'patchwork_patch', 'placemat', 'table_runner'}


def planning_products():
    return [{**p, 'preview_only': True} for p in LIBRARY['products']
            if p['id'] in PLANNING_IDS and p.get('prototype') and p.get('status') == 'planned']


def recommend(garment,loss_percent=10,*,include_saved_pocket_tote=False):
    if not math.isfinite(loss_percent) or not 0<=loss_percent<=50:
        raise ValueError('Fabric reserve must be between 0 and 50 percent')
    panels=garment.get('computed_panels')
    if not panels:
        raise ValueError('Generate source panels before requesting products')
    require_cutting_stock(panels)
    area_summary=summarize_area(panels)
    total=area_summary['total_panel_area_cm2']
    observed=all(p.get('measurement_confirmation_id') for p in panels)
    available=round(total*(1-loss_percent/100),2)
    dress = observed and garment.get('garment_type') == 'maxi_dress'
    assumed_back = [
        {**panel, 'id': 'back-' + panel['id'], 'name': panel['name'] + ' (estimated back)'}
        for panel in panels if dress and panel['name'] in ('Bodice', 'Skirt')
    ]
    back_area = summarize_area(assumed_back)['total_panel_area_cm2']
    combined_budget = (total + back_area) * (1-loss_percent/100)
    candidates=[];excluded=[];back_options=[]
    for product in products() + planning_products():
        if product['id']=='pocket_tote' and not include_saved_pocket_tote:
            continue
        required=round(sum(p['width_cm']*p['height_cm']*p['quantity'] for p in product['pieces']),2)
        fabric=(garment.get('confirmed_fabric') or {}).get('fabric')
        woven_wool = fabric == 'wool' and product['id'] in WOVEN_WOOL_PRODUCTS
        construction = product['fabric_requirements']['construction']
        if woven_wool:
            construction += ' Use stable woven wool and check that it holds seams. For totes, test the handles and reinforce them if needed.'
        if fabric and fabric not in product['fabric_requirements']['supported_appearances'] and not woven_wool:
            excluded.append({'id':product['id'],'name':product['name'],'reason':'fabric_suitability','required_area_cm2':required});continue
        allowed = COMPATIBILITY.get(garment.get('garment_type'))
        if not product.get('preview_only') and not garment.get('confirmed_fabric') and allowed is not None and product['id'] not in allowed:
            excluded.append({'id':product['id'],'name':product['name'],'reason':'garment_compatibility','required_area_cm2':required});continue
        pieces = product['pieces']
        layout = None
        if required <= available + 1e-7:
            layout = pack(panels,pieces,bottom_first=True) or pack(panels,pieces) or pack(panels,pieces,reverse=True)
        if layout is None:
            reason = 'insufficient_area' if required > available + 1e-7 else 'no_layout_found'
            excluded.append({'id':product['id'],'name':product['name'],'reason':reason,'required_area_cm2':required})
            if assumed_back and not product.get('preview_only') and required <= combined_budget + 1e-7:
                combined = panels + assumed_back
                if pack(combined,pieces,bottom_first=True) or pack(combined,pieces) or pack(combined,pieces,reverse=True):
                    back_options.append({key: product[key] for key in ('id','name','size_label')} | {
                        'required_area_cm2': required, 'material_note': construction,
                    })
            continue
        candidates.append({**product,'fabric_requirements':{**product['fabric_requirements'],'construction':construction},'required_area_cm2':required,'utilization_percent':round(required/available*100,1),
            'remaining_area_cm2':round(available-required,2),'fit_status':('prototype_planning_layout' if product.get('preview_only') else 'reviewed_region_layout' if observed else 'verified_template_layout'),'layout':layout,
            'area_budget_basis':'cut_bounding_boxes',
            'fit_explanation':(f"Prototype bounding boxes fit the available regions within the {loss_percent:g}% reserve. "
                "Body fit, seam matching, openings and construction still need pattern-maker review. Planning preview only."
                if product.get('preview_only') else
                f"All {sum(p['quantity'] for p in product['pieces'])} cut pieces pass the geometry precheck inside {'reviewed visible regions' if observed else 'database-size panels'}, within the {loss_percent:g}% reserve budget. Verify actual fabric before cutting."),
            'material_status':'requires_physical_check' if fabric else 'unknown_requires_manual_check',
            'material_note':('Confirmed appearance: '+fabric.replace('_',' ')+'. ' if fabric else 'Fabric unknown. ')+construction})
    candidates.sort(key=lambda p:(bool(p.get('preview_only')),-p['utilization_percent'],p['id']))
    return {'garment_id':garment['id'],'source_area_cm2':total,'available_area_cm2':available,'loss_percent':loss_percent,
            'source_size':garment.get('size_label'),'source_type':garment.get('garment_type'),
            'measurement_basis':area_summary['measurement_basis'],'dimension_source':'confirmed_visible_regions' if observed else 'sqlite_size_panel_templates','fit_method':'conservative_greedy_rectangle_precheck_v1',
            'source_fingerprint':fingerprint(panels),'candidates':candidates,'excluded':excluded,
            'estimated_back_area_cm2':back_area,'estimated_front_back_area_cm2':round(total+back_area,2),'back_options':back_options,
            'confirmed_fabric':garment.get('confirmed_fabric'),
            'selected_product':garment.get('selected_product'),'completed':garment.get('status')=='upcycled'}
