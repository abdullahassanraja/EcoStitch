"""Prototype product catalogue and conservative rectangle packing into template polygons.

This bounded greedy precheck can miss possible layouts. Positive results cover the
template geometry only, not the actual garment, grain, damage or sewing accuracy.
"""
import hashlib
import json
import math
from app.services import local_store
from app.services.panel_geometry import summarize_area


def piece(name, width, height, quantity=1, rotate=False):
    return {'name':name, 'finished_width_cm':width, 'finished_height_cm':height,
            'seam_allowance_cm':1, 'width_cm':width+2, 'height_cm':height+2,
            'quantity':quantity, 'allow_rotate':rotate}


CATALOGUE = [
    {'id':'everyday_tote','name':'Everyday tote','category':'Bag','description':'A simple tote with two fabric handles.',
     'pieces':[piece('Body',28,32,2),piece('Handle',4,44,2)],'extras':[]},
    {'id':'mini_tote','name':'Mini tote','category':'Bag','description':'A compact bag for everyday essentials.',
     'pieces':[piece('Body',20,24,2),piece('Handle',4,28,2)],'extras':[]},
    {'id':'zip_pouch','name':'Zip pouch','category':'Accessory','description':'Keep small essentials together.',
     'pieces':[piece('Body',20,14,2)],'extras':['20 cm zipper']},
    {'id':'drawstring_bag','name':'Drawstring bag','category':'Bag','description':'A reusable storage or gift bag.',
     'pieces':[piece('Body',24,30,2),piece('Casing',24,4,2)],'extras':['Drawstring cord']},
    {'id':'cushion_cover','name':'Envelope cushion cover','category':'Home','description':'A cover with an overlapping back.',
     'pieces':[piece('Front',36,36),piece('Back',36,24,2)],'extras':['Cushion insert']},
    {'id':'scrunchie','name':'Scrunchie','category':'Accessory','description':'A small project for a long fabric remnant.',
     'pieces':[piece('Fabric strip',48,10,rotate=True)],'extras':['Elastic']},
    {'id':'patchwork_pouch','name':'Patchwork pouch','category':'Accessory','description':'Join smaller pieces into a useful pouch.',
     'pieces':[piece('Patch',10,12,6,rotate=True)],'extras':['Zipper or closure']},
]


def products():
    with local_store.connection() as db:
        for product in CATALOGUE:
            value = {**product, 'version':1, 'template_basis':'prototype_cut_dimensions'}
            db.execute('INSERT OR IGNORE INTO product_templates VALUES (?,?)', (product['id'],json.dumps(value)))
        rows = db.execute('SELECT document FROM product_templates ORDER BY id').fetchall()
    return [json.loads(row['document']) for row in rows]


def fingerprint(panels):
    return hashlib.sha256(json.dumps(panels,sort_keys=True,separators=(',',':')).encode()).hexdigest()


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


def pack(panels,pieces):
    stocks=[]
    for panel in panels:
        width,height=panel['dimensions_cm']['width'],panel['dimensions_cm']['height']
        for index in range(panel.get('quantity',1)):
            stocks.append({'id':f"{panel['id']}:{index+1}",'source_id':panel['id'],
                'width_cm':width,'height_cm':height,'outline':panel['outline'],
                'polygon':[[u*width,v*height] for u,v in panel['outline']],
                'holes':[[[u*width,v*height] for u,v in hole] for hole in panel.get('holes',[])], 'placements':[]})
    targets=[{**p,'piece_id':f'{index+1}:{q+1}'} for index,p in enumerate(pieces) for q in range(p['quantity'])]
    targets.sort(key=lambda p: (-p['width_cm']*p['height_cm'],p['piece_id']))
    for target in targets:
        found=False
        for stock in stocks:
            orientations=[(target['width_cm'],target['height_cm'],False)]
            if target['allow_rotate'] and target['width_cm']!=target['height_cm']:
                orientations.append((target['height_cm'],target['width_cm'],True))
            for width,height,rotated in orientations:
                if width>stock['width_cm'] or height>stock['height_cm']:
                    continue
                # Integer-centimetre search plus exact edges of already placed pieces.
                xs=sorted(set(range(math.floor(stock['width_cm']-width)+1)) | {round(p['x_cm']+p['width_cm'],6) for p in stock['placements']})
                ys=sorted(set(range(math.floor(stock['height_cm']-height)+1)) | {round(p['y_cm']+p['height_cm'],6) for p in stock['placements']})
                for y in ys:
                    for x in xs:
                        if x+width>stock['width_cm']+1e-7 or y+height>stock['height_cm']+1e-7:
                            continue
                        if any(x<p['x_cm']+p['width_cm']-1e-7 and x+width>p['x_cm']+1e-7 and y<p['y_cm']+p['height_cm']-1e-7 and y+height>p['y_cm']+1e-7 for p in stock['placements']):
                            continue
                        if contains_rectangle(stock['polygon'],x,y,width,height) and not overlaps_hole(stock['holes'],x,y,width,height):
                            stock['placements'].append({'piece_id':target['piece_id'],'name':target['name'],'x_cm':x,'y_cm':y,'width_cm':width,'height_cm':height,'rotated':rotated})
                            found=True;break
                    if found:break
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


def recommend(garment,loss_percent=10):
    if not math.isfinite(loss_percent) or not 0<=loss_percent<=50:
        raise ValueError('Fabric reserve must be between 0 and 50 percent')
    panels=garment.get('computed_panels')
    if not panels:
        raise ValueError('Generate source panels before requesting products')
    area_summary=summarize_area(panels)
    total=area_summary['total_panel_area_cm2']
    observed=all(p.get('measurement_confirmation_id') for p in panels)
    available=round(total*(1-loss_percent/100),2)
    candidates=[];excluded=[]
    for product in products():
        required=round(sum(p['width_cm']*p['height_cm']*p['quantity'] for p in product['pieces']),2)
        allowed = COMPATIBILITY.get(garment.get('garment_type'))
        if allowed is not None and product['id'] not in allowed:
            excluded.append({'id':product['id'],'name':product['name'],'reason':'garment_compatibility','required_area_cm2':required});continue
        if required>available+1e-7:
            excluded.append({'id':product['id'],'name':product['name'],'reason':'insufficient_area','required_area_cm2':required});continue
        layout=pack(panels,product['pieces'])
        if layout is None:
            excluded.append({'id':product['id'],'name':product['name'],'reason':'no_layout_found','required_area_cm2':required});continue
        candidates.append({**product,'required_area_cm2':required,'utilization_percent':round(required/available*100,1),
            'remaining_area_cm2':round(available-required,2),'fit_status':'reviewed_region_layout' if observed else 'verified_template_layout','layout':layout,
            'fit_explanation':f"All {sum(p['quantity'] for p in product['pieces'])} cut pieces pass the geometry precheck inside {'reviewed visible regions' if observed else 'database-size panels'}, within the {loss_percent:g}% reserve budget. Verify actual fabric before cutting.",
            'material_note':'Category-based suggestion. Confirm fabric strength, stretch, grain and condition before cutting.'})
    candidates.sort(key=lambda p:(-p['utilization_percent'],p['id']))
    return {'garment_id':garment['id'],'source_area_cm2':total,'available_area_cm2':available,'loss_percent':loss_percent,
            'source_size':garment.get('size_label'),'source_type':garment.get('garment_type'),
            'measurement_basis':area_summary['measurement_basis'],'dimension_source':'confirmed_visible_regions' if observed else 'sqlite_size_panel_templates','fit_method':'conservative_greedy_rectangle_precheck_v1',
            'source_fingerprint':fingerprint(panels),'candidates':candidates,'excluded':excluded,
            'confirmed_fabric':garment.get('confirmed_fabric'),
            'selected_product':garment.get('selected_product'),'completed':garment.get('status')=='upcycled'}
