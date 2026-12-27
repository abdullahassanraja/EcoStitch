"""Original geometric product scenes; no stock photographs or generated fabric."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build():
    library=json.loads((ROOT/'config/product_panels.json').read_text(encoding='utf-8'))
    scenes={}
    for product in library['products']:
        if product.get('status')!='active':continue
        components=[]
        def add(name,patch,quad,uv=None,detail=True):
            components.append(dict(name=name,patch=patch,quad=quad,uv=uv or [0,0,1,1],
                shading=.055,stitching=detail,shadow=True))
        family=product['family']
        if family in ('tote','mini_tote'):
            # Each handle is three adjacent UV strips from its actual cut patch.
            for index,dx in ((1,0),(2,32)):
                ident=f'2:{index}'
                add('Handle left',ident,[[280+dx,330],[308+dx,330],[316+dx,115],[290+dx,115]],[0,0,1,.4])
                add('Handle crown',ident,[[290+dx,115],[316+dx,115],[560+dx,115],[580+dx,140]],[0,.4,1,.6])
                add('Handle right',ident,[[552+dx,135],[580+dx,140],[600+dx,330],[571+dx,330]],[0,.6,1,1])
            add('Rear body','1:2',[[235,285],[674,300],[710,730],[200,730]])
            add('Front body','1:1',[[210,320],[650,310],[680,750],[180,750]])
        elif family=='zipper_pouch':
            add('Rear body','1:2',[[185,305],[680,280],[720,630],[190,650]])
            add('Front body','1:1',[[180,330],[695,310],[710,655],[165,670]])
        elif family=='cushion_cover':
            add('Envelope back upper','2:1',[[210,160],[704,185],[715,550],[180,525]])
            add('Envelope back lower','2:2',[[180,400],[715,420],[700,715],[185,735]])
            add('Front cushion','1:1',[[175,205],[675,180],[720,710],[190,750]])
        else:
            w=product['pieces'][0]['finished_width_cm'];h=product['pieces'][0]['finished_height_cm']
            ratio=w/h
            span_w=min(660,520*ratio);span_h=span_w/ratio
            left=(900-span_w)/2;top=(900-span_h)/2
            quad=[[left+12,top],[left+span_w,top+12],[left+span_w-12,top+span_h],[left,top+span_h-8]]
            for q in reversed(range(1,product['pieces'][0]['quantity']+1)):
                add('Backing' if q>1 else 'Visible face',f'1:{q}',[[x+(q-1)*5,y-(q-1)*5] for x,y in quad])
        scenes[product['id']]=dict(version=1,canvas=[900,900],background='white',
            original_design=True,illustrative=True,components=components,
            details='Original geometric silhouette, soft contact shadows, seams and subtle folds; no external product image.')
    (ROOT/'config/product_mockups.json').write_text(json.dumps(dict(version=1,products=scenes),indent=2)+'\n',encoding='utf-8')
    for product in library['products']:
        product['mockup']=dict(template_id=product['id'] if product['id'] in scenes else None,
            status='ready' if product['id'] in scenes else 'planned',engine='opencv_perspective_v1')
        if product['id'] in scenes:
            family=product['family']
            product['assembly_references']=(['P1 body pair: sides and bottom; upper edges remain the opening.',
                'P2 handle pair: reference attachments on P1 upper edges; verify strength before making.'] if family in ('tote','mini_tote') else
                ['P1 body pair: zipper opening at upper edges; remaining perimeter joins.'] if family=='zipper_pouch' else
                ['P1 front to P2 overlapping envelope backs; verify overlap and finished insert fit.'] if family=='cushion_cover' else
                ['P1 perimeter: specified double-fold hem reference.'] if family in ('scarf','table_runner') else
                ['P1 joining allowances: retain for later patchwork seams.'] if family=='patchwork_patch' else
                ['P1 front/back pair: perimeter joining reference; verify edge finish.'])
    (ROOT/'config/product_panels.json').write_text(json.dumps(library,indent=2)+'\n',encoding='utf-8')
    print(f'Saved {len(scenes)} original product mockup scenes.')


if __name__=='__main__':build()
