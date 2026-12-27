"""Extend the local knowledge base without activating unfinished patterns."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
GROUPS={
    'Bags':['tote','mini_tote','zipper_pouch','pencil_case','coin_purse','drawstring_bag','sling_bag','phone_sleeve'],
    'Clothing':['vest','crop_top','sleeveless_top','shorts','mini_skirt','cropped_jacket','bolero_jacket','apron'],
    'Wearable accessories':['fingerless_gloves','mittens','socks','beanie','headband','scrunchie','scarf','bucket_hat'],
    'Home accessories':['cushion_cover','placemat','coaster','table_runner','fabric_basket','oven_mitt','tissue_holder','wall_organizer'],
    'Scrap products':['keychain','bookmark','cardholder','fabric_bracelet','patchwork_patch','glasses_case','cable_organizer','denim_flower'],
}
ALIASES={'tote':'tote','pouch':'zipper_pouch','cushion':'cushion_cover'}
PLANNED={
    'pencil_case':('Small stationery case',[('Body','rectangle',2)],['Zipper','Lining optional'],'medium'),
    'coin_purse':('Pocket',[('Outer body','rectangle',2),('Lining','rectangle',2)],['Zipper or clasp'],'medium'),
    'drawstring_bag':('Small',[('Body','rectangle',2),('Casing','rectangle',2)],['Cord'],'easy'),
    'sling_bag':('Small',[('Body','curved',2),('Gusset','strip',1),('Strap','strip',1)],['Closure','Strap hardware','Reinforcement'],'medium'),
    'phone_sleeve':('Device-specific',[('Outer body','rectangle',2),('Lining','rectangle',2)],['Padding','Closure optional'],'easy'),
    'crop_top':('Body measurements required',[('Front','bodice',1),('Back','bodice',1)],['Edge finishing'],'advanced'),
    'sleeveless_top':('Body measurements required',[('Front','bodice',1),('Back','bodice',1)],['Binding'],'advanced'),
    'mini_skirt':('Waist/hip measurements required',[('Front','trapezoid',1),('Back','trapezoid',1),('Waistband','strip',1)],['Elastic or zipper'],'advanced'),
    'cropped_jacket':('Body measurements required',[('Front','bodice',2),('Back','bodice',1),('Sleeve','sleeve',2),('Facing','curved',2)],['Fasteners','Interfacing'],'advanced'),
    'bolero_jacket':('Body measurements required',[('Front','bodice',2),('Back','bodice',1),('Sleeve','sleeve',2)],['Binding'],'advanced'),
    'apron':('Adult adjustable',[('Body','apron',1),('Neck strap','strip',1),('Waist tie','strip',2)],['Strap hardware optional'],'medium'),
    'fingerless_gloves':('Hand measurements required',[('Hand','hand',2),('Thumb','curved',2)],['Stretch thread'],'advanced'),
    'mittens':('Hand measurements required',[('Palm','mitten',2),('Back','mitten',2),('Thumb','curved',2)],['Insulating lining','Cuff'],'advanced'),
    'socks':('Foot measurements required',[('Foot','sock',2),('Sole','curved',2),('Cuff','strip',2)],['Stretch thread'],'advanced'),
    'beanie':('Head circumference required',[('Crown','curved',2),('Band','strip',1)],['Stretch thread'],'medium'),
    'headband':('Head circumference required',[('Band','strip',1)],['Elastic or stretch fabric'],'easy'),
    'scrunchie':('Regular',[('Tube','rectangle',1)],['Elastic'],'easy'),
    'bucket_hat':('Head circumference required',[('Crown','circle',1),('Side','curved',2),('Brim','annulus',2)],['Interfacing','Lining'],'advanced'),
    'fabric_basket':('Small',[('Side','rectangle',4),('Base','rectangle',1),('Lining','set',1)],['Stabilizer'],'medium'),
    'oven_mitt':('Adult',[('Outer','mitten',2),('Lining','mitten',2),('Insulation','mitten',2)],['Certified heat-rated insulation','Heat-safe binding'],'advanced'),
    'tissue_holder':('Pack-specific',[('Body','rectangle',1)],['Thread'],'easy'),
    'wall_organizer':('Small',[('Backing','rectangle',2),('Pocket','rectangle',3),('Hanging loop','strip',2)],['Hanging rod','Reinforcement'],'medium'),
    'keychain':('Small',[('Strap','strip',1)],['Key ring','Load-bearing reinforcement'],'easy'),
    'cardholder':('Card-specific',[('Outer','rectangle',2),('Pocket','rectangle',2)],['Interfacing'],'medium'),
    'fabric_bracelet':('Wrist-specific',[('Band','strip',1)],['Closure'],'easy'),
    'glasses_case':('Glasses-specific',[('Outer','rectangle',2),('Lining','rectangle',2)],['Padding','Closure optional'],'medium'),
    'cable_organizer':('Small',[('Strap','rounded_rectangle',2)],['Snap or hook-and-loop'],'easy'),
    'denim_flower':('Small',[('Petal','petal',5),('Center','circle',1)],['Backing','Thread or suitable adhesive'],'medium'),
}
STRETCH={'fingerless_gloves','socks','beanie'}


def main():
    path=ROOT/'config/product_panels.json'
    library=json.loads(path.read_text(encoding='utf-8'));products=library['products']
    categories={family:category for category,families in GROUPS.items() for family in families}
    stable=['cotton','cotton_mixed','denim','polyester']
    for p in products:
        p['family']=('mini_tote' if p['id']=='mini_tote' else ALIASES.get(p['family'],p['family']))
    # These flat products reuse the existing rectangle renderer and fit engine.
    flat=[('placemat','Regular',40,28,2,'Turned two-layer mat','easy'),
          ('coaster','Square',10,10,2,'Turned two-layer coaster','easy'),
          ('table_runner','Short',80,25,1,'Flat runner with double-fold hems','easy'),
          ('scarf','Short',90,18,1,'Flat woven scarf with double-fold hems','easy'),
          ('bookmark','Regular',5,18,2,'Turned two-layer fabric bookmark','easy'),
          ('patchwork_patch','Square',10,10,1,'Square patch with joining allowances','easy')]
    ids={p['id'] for p in products}
    for family,size,w,h,q,description,difficulty in flat:
        if family in ids:continue
        hem=family in ('table_runner','scarf')
        products.append(dict(id=family,name=family.replace('_',' ').title(),family=family,size_label=size,
            description=description,category=categories[family],difficulty=difficulty,version=4,
            template_basis='reviewed_flat_rectangle_specification',extras=['Matching thread'],
            pieces=[dict(name='Main panel' if q==1 else 'Front / back',label='Main panel' if q==1 else 'Front / back',
                shape='rectangle',finished_width_cm=w,finished_height_cm=h,width_cm=w+2,height_cm=h+2,
                quantity=q,seam_allowance_cm=1,seam_allowance_edges='all_edges',
                edge_finish='double_fold_0.5_plus_0.5_cm' if hem else '1_cm_joining_allowance',allow_rotate=True)],
            fabric_requirements=dict(supported_appearances=stable if family!='scarf' else ['cotton','cotton_mixed','silk','viscose','polyester','wool'],
                construction='Stable clean fabric; check thickness, drape, grain, fraying and condition. '+
                ('Decorative/general use only; no heat protection or absorbency claim.' if family in ('coaster','placemat') else 'Physical suitability must be checked.'),
                unknown_policy='conditional_manual_check')))
    present={p['family'] for p in products}
    for family,(size,parts,extras,difficulty) in PLANNED.items():
        if family in present:continue
        products.append(dict(id=family,name=family.replace('_',' ').title(),family=family,category=categories[family],
            size_label=size,difficulty=difficulty,version=4,description='Planned template; not available for recommendations.',
            pieces=[dict(name=name,label=name,shape=shape,quantity=q,width_cm=None,height_cm=None,
                         finished_width_cm=None,finished_height_cm=None,seam_allowance_cm=None,
                         seam_allowance_edges='pending_validation',allow_rotate=False) for name,shape,q in parts],extras=extras,
            fabric_requirements=dict(supported_appearances=['denim'] if family=='denim_flower' else stable,
                construction='Material, construction and fit requirements need validation.',unknown_policy='not_recommendable')))
    for p in products:
        p['category']=categories.get(p['family'],'Clothing')
        planned=p.get('prototype',False) or any(v.get('width_cm') is None for v in p['pieces'])
        p['status']='planned' if planned else 'active'
        p['recommendation_enabled']=not planned
        p.setdefault('difficulty','medium' if p['family'] in ('zipper_pouch','cushion_cover') else 'easy')
        p['stretch_requirements']=dict(mode='required' if p['family'] in STRETCH else 'not_required',
            minimum_percent=None,note='Stretch percentage, direction and recovery need testing.' if p['family'] in STRETCH else 'Use stable fabric; fiber appearance does not verify stretch.')
        p['additional_supplies']=list(dict.fromkeys(['Matching thread']+p['extras']))
        p['validation']=dict(level='planned' if planned else 'geometry_specification_checked',
            physical_sample_tested=False,production_fit_verified=False,
            checks=[] if planned else ['complete_panel_dimensions','edge_allowances','quantities','white_panel_renderer','conservative_damage_aware_fit'],
            pending=['Pattern drafting, seam/closure matching and physical prototype validation'] if planned else ['Physical sewing/material suitability check'],
            note='Oven mitt requires certified heat protection tests; garment scraps alone are not safe insulation.' if p['family']=='oven_mitt' else
                 'No invented dimensions for unfinished templates.' if planned else 'Activation is a geometric specification review, not physical product certification.')
        if planned:p['planning_reason']='Unvalidated construction/fit or dimensions. Excluded from recommendations and selection.'
    library.update(version=4,activation_policy='Only explicitly active, geometry-reviewed, non-prototype entries with complete panel specifications may be recommended. Physical suitability remains user-confirmed.',products=products)
    path.write_text(json.dumps(library,indent=2)+'\n',encoding='utf-8')
    print(f"Saved {len(products)} entries: {sum(p['status']=='active' for p in products)} active / {sum(p['status']=='planned' for p in products)} planned.")


if __name__=='__main__':main()
