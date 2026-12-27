"""Illustrative sewing-pattern pieces. Never used as available cutting stock."""
import io
import math
from copy import deepcopy
import cv2
import numpy as np
from PIL import Image, ImageDraw
from app.services import calibration, panel_generator, panel_geometry, segmentation
from app.services.mockup_provider import get_system_font

VERSION = 4
NOTICE = ('Plain illustrative patterns, not a verified cutting layout. '
          'Grain and seam allowances are not verified. '
          'Front/back templates do not add available fabric. Only Cutting View supplies available fabric.')
TYPES = {'short_sleeve_top':'t_shirt', 'long_sleeve_top':'sweater', 'trousers':'pants',
         'sleeved_dress':'maxi_dress', 'sleeveless_dress':'maxi_dress'}


def curve(a, b, c, d, steps=20):
    return [((1-t)**3*np.array(a)+3*(1-t)**2*t*np.array(b)+3*(1-t)*t*t*np.array(c)+t**3*np.array(d)).tolist()
            for t in np.linspace(0, 1, steps+1)]


def outline(kind, dims):
    """Conventional neck/armscye, sleeve-cap and tapered-leg presentation."""
    back=kind.endswith('_back');kind=kind.removesuffix('_back')
    if kind == 'leg':
        if back:
            return ([[.1,.03],[.74,0]]+curve([.74,0],[.78,.12],[.88,.20],[1,.27])[1:]+[[.85,1],[.03,1]])
        return panel_geometry.outline_for_panel(dict(name='Leg',shape='trapezoid',dimensions_cm=dims))
    if kind == 'waistband': return [[0,0],[1,0],[1,1],[0,1]]
    if kind == 'skirt':
        return panel_geometry.outline_for_panel(dict(name='Skirt',shape='trapezoid',dimensions_cm={**dims,
            'top_width':dims['width']*.62,'bottom_width':dims['width']}))
    if kind in ('sleeve', 'long_sleeve'):
        cuff = .28 if kind == 'long_sleeve' else .16
        return (curve([0,.24],[.12,.16],[.25,0],[.5,0])+
                curve([.5,0],[.75,0],[.88,.16],[1,.24])[1:]+[[1-cuff,1],[cuff,1]])
    if kind == 'upper':
        return ([[.1,0],[.9,0]]+curve([.9,0],[.98,.2],[1,.5],[1,.78])[1:]+
                [[.57,1],[.5,.83],[.43,1],[0,.78]]+curve([0,.78],[0,.5],[.02,.2],[.1,0])[1:])
    waist = .12 if kind in ('bodice','sleeveless') else .04
    arm = .33 if kind == 'sleeveless' else .27
    depth=.08 if back else .22
    return ([[.14,0],[.34,.04]]+curve([.34,.04],[.37,depth],[.63,depth],[.66,.04])[1:]+
            [[.86,0]]+curve([.86,0],[.80,.12],[.82,.22],[1,arm])[1:]+
            [[1-waist,1],[waist,1],[0,arm]]+curve([0,arm],[.18,.22],[.20,.12],[.14,0])[1:])


def templates(category, size_label, measured=None):
    if category not in TYPES: raise ValueError('Unsupported pattern category')
    size_label=str(size_label).upper().strip()
    # Reuse the authoritative V0 size templates, but never its hidden-layer quantities.
    base = {p['id']:p for p in panel_generator.generate_panels_for_garment(TYPES[category],size_label)}
    value = measured['measurements'] if measured else {}
    dimensions = {key:float(n) for key,n in value.get('dimensions_cm', {}).items()
                  if isinstance(n,(int,float)) and math.isfinite(n) and .5<=n<=400}
    points = {p['name']:p for p in (measured or {}).get('points', [])}
    pieces = []
    def number(key, default):
        n = dimensions.get(key)
        return float(n) if isinstance(n,(int,float)) and math.isfinite(n) and .5 <= n <= 400 else float(default)
    def add(identifier, name, kind, width, height, width_source, height_source, source_id):
        dims = dict(width=round(width,3),height=round(height,3))
        poly = outline(kind,dims)
        area = abs(cv2.contourArea(np.asarray(poly,'float32')))*width*height
        pieces.append(dict(id=identifier,name=name,kind=kind,dimensions_cm=dims,outline=poly,
            area_cm2=round(area,2),area_kind='illustrative_template_area',quantity=1,
            counted_as_available_fabric=False,source_panel_id=source_id,
            width_source=width_source,height_source=height_source,
            measurement_basis=value.get('basis','standard_size_template_estimate'),
            measurement_mode=value.get('mode','standard_size_fallback'),
            seam_allowance_included=False,production_pattern_verified=False))
    if category == 'trousers':
        waist = number('flat_waist_width_cm',base['C1']['dimensions_cm']['width']/2)
        left = number('left_outseam_cm',base['A1']['dimensions_cm']['height'])
        right = number('right_outseam_cm',base['A2']['dimensions_cm']['height'])
        upper = max(5., min(left,right)*.25)
        upper_source='template_ratio_of_outseam' if any(k in dimensions for k in ('left_outseam_cm','right_outseam_cm')) else 'V0_standard_size'
        required = ('waist_L','waist_R','crotch')
        if all(n in points and points[n].get('source') in ('user','model02b') for n in required):
            xy=calibration.transform([[points[n]['x'],points[n]['y']] for n in required],value['calibration']['homography'])
            distance=float(np.linalg.norm(xy[2]-(xy[0]+xy[1])/2))
            if 2 < distance < min(left,right)*.6: upper=distance;upper_source='confirmed_waist_to_crotch'
        source = 'confirmed_flat_waist' if 'flat_waist_width_cm' in dimensions else 'V0_standard_size'
        add('A1','Upper section','upper',waist,upper,source,upper_source,'V3')
        for code,side,length,stock in [('B1','A',left,'V1'),('B2','B',right,'V2')]:
            add(code,'Leg '+side,'leg',waist*.55,max(5.,length-upper),'template_proportion_of_waist',
                'confirmed_outseam_less_upper_section' if dimensions else 'V0_standard_size',stock)
    else:
        dress=category.endswith('dress'); body=base['A1']['dimensions_cm']
        base_length=body['height']+(base['B1']['dimensions_cm']['height'] if dress else 0)
        length=number('length_cm',base_length)
        spans=[dimensions[key] for key in ('upper_width_cm','hem_width_cm') if key in dimensions]
        width=number('upper_width_cm',body['width']) if dress else max(spans,default=body['width'])
        width_confirmed='upper_width_cm' in dimensions or (not dress and 'hem_width_cm' in dimensions)
        if dress:
            ratio=body['height']/base_length
            bodice_height=length*ratio
            bodice_source='V0_bodice_ratio_of_confirmed_length' if 'length_cm' in dimensions else 'V0_standard_size'
            skirt=base['B1']['dimensions_cm']
            skirt_width=number('hem_width_cm',skirt['width']);skirt_height=length*(1-ratio)
            skirt_source='V0_skirt_ratio_of_confirmed_length' if 'length_cm' in dimensions else 'V0_standard_size'
            # Quick image anchors can give a very shallow bodice. Use honest V0
            # illustration proportions rather than stretching measured labels.
            if value.get('mode')=='quick':
                if not .65 <= bodice_height/width <= 1.5:
                    bodice_height=width*body['height']/body['width'];bodice_source='V0_aspect_ratio_fallback'
                if not .8 <= skirt_height/skirt_width <= 2.:
                    skirt_height=skirt_width*skirt['height']/skirt['width'];skirt_source='V0_aspect_ratio_fallback'
            add('A1','Bodice','sleeveless' if category=='sleeveless_dress' else 'bodice',width,bodice_height,
                'confirmed_upper_width' if width_confirmed else 'V0_standard_size',bodice_source,'V1' if category=='sleeveless_dress' else 'V3')
            add('A2','Skirt','skirt',skirt_width,skirt_height,
                'confirmed_hem_width' if 'hem_width_cm' in dimensions else 'V0_standard_size',skirt_source,'V2' if category=='sleeveless_dress' else 'V4')
        else:
            add('A1','Body','body',width,length,'confirmed_upper_or_hem_span' if width_confirmed else 'V0_standard_size',
                'confirmed_length' if 'length_cm' in dimensions else 'V0_standard_size','V3')
        if category != 'sleeveless_dress':
            long = category=='long_sleeve_top'
            for code,side,stock in [('B1','A','V1'),('B2','B','V2')]:
                key='left_sleeve_cm' if side=='A' else 'right_sleeve_cm'
                anchors=['upper_L','sleeve_edge_L'] if side=='A' else ['upper_R','sleeve_edge_R']
                reliable=all(p in points and points[p].get('source') in ('user','model02b') for p in anchors)
                fallback=(58 if long else 22)*panel_generator.SIZE_SCALE_FACTORS[size_label]
                sleeve_length=number(key,fallback) if reliable else fallback
                standard_width=24*panel_generator.SIZE_SCALE_FACTORS[size_label]
                sleeve_width=width*(24/52) if width_confirmed else standard_width
                add(code,'Sleeve '+side,'long_sleeve' if long or sleeve_length>width*.8 else 'sleeve',sleeve_width,sleeve_length,
                    'V0_sleeve_ratio_of_body_span' if width_confirmed else 'V0_standard_size',
                    'confirmed_shoulder_to_cuff' if reliable and key in dimensions else 'standard_size_fallback',stock)
    return front_back(pieces,category,base,dimensions)


def front_back(pieces, category, base, dimensions):
    """Show conventional front/back templates, without inferring hidden material."""
    result=[]
    def copy(piece, code, name, side, mirror=False, kind=None, dims=None):
        item=deepcopy(piece);item.update(id=code,name=name,pattern_side=side,photo_side_verified=False)
        if kind: item['kind']=kind
        if dims: item['dimensions_cm']=dims
        item['outline']=outline(item['kind'],item['dimensions_cm'])
        if mirror: item['outline']=[[1-u,v] for u,v in item['outline']]
        d=item['dimensions_cm'];item['area_cm2']=round(abs(cv2.contourArea(np.asarray(item['outline'],'float32')))*d['width']*d['height'],2)
        item['surface_note']='Back-side design is not observed; illustrative template only.' if side=='back' else 'Template orientation; uploaded photo orientation is not established.'
        result.append(item)
        return item
    if category=='trousers':
        upper=pieces[0]['dimensions_cm']['height']
        for side,leg in zip(('A','B'),pieces[1:]):
            for surface,prefix in (('front','A'),('back','B')):
                number='1' if side=='A' else '2';dims={**leg['dimensions_cm'],'height':round(leg['dimensions_cm']['height']+upper,3)}
                item=copy(leg,prefix+number,'Leg '+side+' · '+surface,surface,mirror=side=='B',kind='leg_back' if surface=='back' else 'leg',dims=dims)
                item['height_source']='confirmed_outseam' if ('left_outseam_cm' if side=='A' else 'right_outseam_cm') in dimensions else 'V0_standard_size'
        band=copy(pieces[0],'C1','Waistband','wrap',kind='waistband',dims=dict(width=round(pieces[0]['dimensions_cm']['width']*2,3),height=base['C1']['dimensions_cm']['height']))
        band.update(width_source='template_circumference_from_flat_waist',height_source='V0_standard_size')
        return sorted(result,key=lambda p:p['id'])
    dress=category.endswith('dress');main=pieces[0]
    copy(main,'A1',main['name']+' · front','front')
    copy(main,'A2',main['name']+' · back','back',kind=main['kind']+'_back')
    if dress:
        copy(pieces[1],'B1','Skirt · front','front');copy(pieces[1],'B2','Skirt · back','back',kind='skirt_back')
    for i,sleeve in enumerate(pieces[2:] if dress else pieces[1:],1):
        copy(sleeve,('C' if dress else 'B')+str(i),sleeve['name'],'wrap')
    return result


def arrange(pieces):
    """Pair front/back pieces by row, using one physical scale throughout."""
    groups={}
    for p in pieces: groups.setdefault(p['id'][0],[]).append(p)
    gap=6.;margin=4.;header=6.;footer=12.;row_gap=3.
    widths=[sum(max(26.,p['dimensions_cm']['width']) for p in row)+gap*(len(row)-1) for row in groups.values()]
    width=max(widths)+2*margin;y=8.
    for row,row_width in zip(groups.values(),widths):
        x=(width-row_width)/2;row_height=max(p['dimensions_cm']['height'] for p in row)
        for p in row:
            d=p['dimensions_cm'];slot=max(26.,d['width'])
            p['layout_cm']=dict(x=x+(slot-d['width'])/2,y=y+header,width=d['width'],height=d['height'])
            p['label_y_cm']=y+2;p['annotation_y_cm']=y+header+row_height+3
            x+=slot+gap
        y+=header+row_height+footer+row_gap
    return dict(width=width,height=y-row_gap+margin)


def sample_texture(image, usable, matrix=None):
    """Find an interior rectangle containing only confirmed usable photo pixels."""
    if image.size != (usable.shape[1],usable.shape[0]): raise ValueError('Texture mask coordinates differ from photograph')
    safe=cv2.erode(usable.astype('uint8'),np.ones((3,3),'uint8'))
    if not safe.any(): return None,dict(available=False,warning='No safe interior texture swatch; templates remain untextured.')
    distance=cv2.distanceTransform(safe,cv2.DIST_C,3)
    y,x=np.unravel_index(distance.argmax(),distance.shape)
    radius=max(0,int(distance[y,x])-1);x0=max(0,x-radius);x1=min(safe.shape[1],x+radius+1);y0=max(0,y-radius);y1=min(safe.shape[0],y+radius+1)
    # Expand the square without admitting background, holes or excluded damage.
    while x0>0 and safe[y0:y1,x0-1].all(): x0-=1
    while x1<safe.shape[1] and safe[y0:y1,x1].all(): x1+=1
    while y0>0 and safe[y0-1,x0:x1].all(): y0-=1
    while y1<safe.shape[0] and safe[y1,x0:x1].all(): y1+=1
    if min(x1-x0,y1-y0)<4: return None,dict(available=False,warning='Usable texture patch is too small; templates remain untextured.')
    # Prefer a representative patch with little broad lighting variation. This
    # avoids repeating whole photographic folds; the chosen pixels stay unchanged.
    rgb=np.asarray(image.convert('RGB'))
    interior=rgb[y0:y1,x0:x1];side=min(64,interior.shape[0],interior.shape[1])
    smooth=cv2.GaussianBlur(interior.astype('float32'),(0,0),max(1,side/8))
    reference=np.median(interior.reshape(-1,3),axis=0)
    candidates=[]
    for top in np.unique(np.linspace(0,interior.shape[0]-side,min(10,interior.shape[0]-side+1),dtype=int)):
        for left in np.unique(np.linspace(0,interior.shape[1]-side,min(10,interior.shape[1]-side+1),dtype=int)):
            patch=smooth[top:top+side,left:left+side]
            score=float(patch.var(axis=(0,1)).sum()+.2*((patch.mean(axis=(0,1))-reference)**2).sum())
            candidates.append((score,int(left),int(top)))
    _,left,top=min(candidates)
    x0+=left;y0+=top;x1=x0+side;y1=y0+side
    assert safe[y0:y1,x0:x1].all()
    x=(x0+x1)/2;y=(y0+y1)/2
    pitch=.15
    if matrix is not None:
        p=calibration.transform([[x,y],[x+1,y],[x,y+1]],matrix)
        pitch=math.sqrt(abs(float(np.linalg.det(np.stack([p[1]-p[0],p[2]-p[0]])))))
    return image.convert('RGB').crop((x0,y0,x1,y1)),dict(available=True,source_rect_px=[int(x0),int(y0),int(x1),int(y1)],
        cm_per_pixel=max(.005,min(2.,pitch)),sampling='unchanged low-shading interior photograph patch',
        repeated_for_illustration=True,warning='Repeated swatch; actual motif placement and grain are not established.')


def render(pieces, swatch, texture):
    """Shared generated assets for browser pieces, exports and reproducible render evidence."""
    assets={};resolution=6.;view=arrange(pieces)
    for piece in pieces:
        width=piece['dimensions_cm']['width'];length=piece['dimensions_cm']['height']
        size=(max(1,math.ceil(width*resolution)),max(1,math.ceil(length*resolution)))
        fill=Image.new('RGBA',size,'white')
        if swatch is not None:
            # Isotropic resampling only: never stretch a photograph to fit a template.
            factor=texture['cm_per_pixel']*resolution
            crop=swatch.crop((0,0,min(swatch.width,math.ceil(size[0]/factor)),min(swatch.height,math.ceil(size[1]/factor))))
            tile=crop.resize((max(1,round(crop.width*factor)),max(1,round(crop.height*factor))),Image.Resampling.NEAREST)
            repeated=np.tile(np.asarray(tile),(math.ceil(size[1]/tile.height),math.ceil(size[0]/tile.width),1))
            fill=Image.fromarray(repeated[:size[1],:size[0]]).convert('RGBA')
        polygon=[(u*(size[0]-1),v*(size[1]-1)) for u,v in piece['outline']]
        alpha=Image.new('L',size);ImageDraw.Draw(alpha).polygon(polygon,fill=255)
        fill.putalpha(alpha);ImageDraw.Draw(fill).line(polygon+[polygon[0]],fill='#26382c',width=2)
        assets['pattern_'+piece['id']]=segmentation.png(fill)
    # Readable presentation export. This image is explicitly never a true-size cutting pattern.
    scale=min(1600/view['width'],950/view['height']);sheet=Image.new('RGB',(math.ceil(view['width']*scale),math.ceil(view['height']*scale)),'white')
    draw=ImageDraw.Draw(sheet);font=get_system_font(18);small=get_system_font(14)
    draw.text((16,8),'PATTERN VIEW | ILLUSTRATIVE ONLY',font=font,fill='#17261f')
    for piece in pieces:
        box=piece['layout_cm'];px=box['x']*scale;py=box['y']*scale;w=box['width']*scale;h=box['height']*scale
        source=Image.open(io.BytesIO(assets['pattern_'+piece['id']])).convert('RGBA').resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
        sheet.paste(source,(round(px),round(py)),source)
        draw.text((px,piece['label_y_cm']*scale),piece['id']+' '+piece['name'],font=font,fill='#17261f')
        draw.text((px,piece['annotation_y_cm']*scale),f"{box['width']:.1f} x {box['height']:.1f} cm",font=small,fill='#17261f')
        draw.text((px,(piece['annotation_y_cm']+4)*scale),f"{piece['area_cm2']:.1f} cm2 | illustrative",font=small,fill='#17261f')
    draw.text((16,sheet.height-25),'Plain illustrative templates. Available fabric comes only from Cutting View.',font=small,fill='#17261f')
    assets['pattern_sheet']=segmentation.png(sheet)
    return assets,view


def build(image, usable, category, size_label, measured=None):
    pieces=templates(category,size_label,measured)
    texture=dict(available=False,style='plain',warning='')
    assets,view=render(pieces,None,texture)
    adjusted=any(p['height_source']=='V0_aspect_ratio_fallback' for p in pieces)
    notice=NOTICE+(' Implausible Quick proportions use V0 illustration ratios; confirmed cutting measurements are unchanged.' if adjusted else '')
    return dict(version=VERSION,view_kind='illustrative_patterns',category=category,panels=pieces,
        view_box_cm=view,texture=texture,notice=notice,counted_as_available_fabric=False,
        proportions_adjusted=adjusted,back_design_observed=False),assets
