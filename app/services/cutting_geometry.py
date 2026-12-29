"""Map conservative stock placements back to confirmed photograph pixels."""
import base64
import math
import cv2
import numpy as np
from PIL import Image,ImageDraw
from app.services import calibration,hybrid_panels,local_store,recommendations,segmentation


def sources(confirmed,photo,garment_mask,measured):
    plane=hybrid_panels.plane_matrix(garment_mask,measured['points'],confirmed['category'],
        np.array(measured['measurements']['calibration']['homography'],float))
    result={}
    for panel in confirmed['panels']:
        raw=local_store.download_garment_image(confirmed['mask_urls'][panel['id']])
        mask=segmentation.decode_mask(base64.b64encode(raw).decode(),photo.size,allow_empty=True)
        contours,hierarchy=cv2.findContours(mask.astype('uint8'),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
        parts=[]
        if hierarchy is None:continue
        for i,contour in enumerate(contours):
            if hierarchy[0,i,3]!=-1 or len(contour)<3:continue
            xy=calibration.transform(contour[:,0],plane);low=xy.min(axis=0);span=xy.max(axis=0)-low
            if (span<=0).any():continue
            holes=[calibration.transform(c[:,0],plane) for j,c in enumerate(contours) if hierarchy[0,j,3]==i and len(c)>=3]
            parts.append(dict(low=low,span=span,polygon=(xy-low).tolist(),holes=[(h-low).tolist() for h in holes]))
        if len(parts)!=len(panel['components']):raise ValueError('Source components changed; regenerate garment panels')
        for i,part in enumerate(parts,1):
            ident=f"{panel['id']}.C{i}:1"
            result[ident]=dict(id=ident,source_id=panel['id'],name=panel['name'],plane=plane,mask=mask,
                **part,width_cm=float(part['span'][0]),height_cm=float(part['span'][1]))
    return result


def validate(layout,product,stocks):
    targets={f'{i}:{q}':p for i,p in enumerate(product['pieces'],1) for q in range(1,p['quantity']+1)}
    seen=set();used_stocks=set();result=[]
    for row in layout:
        stock=stocks.get(row['id'])
        if stock is None:raise ValueError('Unknown source region')
        if row['id'] in used_stocks:raise ValueError('A source region must occur only once')
        used_stocks.add(row['id'])
        placed=[]
        for p in row['placements']:
            ident=p['piece_id'];target=targets.get(ident)
            if target is None or ident in seen:raise ValueError('Each required target piece must appear exactly once')
            seen.add(ident);rotated=p.get('rotated',False)
            if type(rotated) is not bool or rotated and not target['allow_rotate']:raise ValueError('Rotation is not permitted for this panel')
            w,h=target['width_cm'],target['height_cm']
            if rotated:w,h=h,w
            x,y=p['x_cm'],p['y_cm']
            if not all(type(v) in (int,float) and math.isfinite(v) for v in (x,y)) or min(x,y)<0:raise ValueError('Placement coordinates must be finite and nonnegative')
            if not recommendations.contains_rectangle(stock['polygon'],x,y,w,h) or recommendations.overlaps_hole(stock['holes'],x,y,w,h):
                raise ValueError('A target crosses unavailable fabric, damage or clearance')
            if any(x<a['x_cm']+a['width_cm']-1e-7 and x+w>a['x_cm']+1e-7 and y<a['y_cm']+a['height_cm']-1e-7 and y+h>a['y_cm']+1e-7 for a in placed):
                raise ValueError('Target panels overlap')
            placed.append(dict(piece_id=ident,panel_id='P'+ident.split(':')[0],name=target['name'],x_cm=x,y_cm=y,
                width_cm=w,height_cm=h,rotated=rotated,cut_outline=[[0,0],[1,0],[1,1],[0,1]]))
        result.append(dict(id=stock['id'],source_id=stock['source_id'],name=stock['name'],
            width_cm=stock['width_cm'],height_cm=stock['height_cm'],
            outline=(np.array(stock['polygon'])/stock['span']).tolist(),
            holes=[(np.array(h)/stock['span']).tolist() for h in stock['holes']],placements=placed))
    if seen!=set(targets):raise ValueError('The cutting layout is missing required panels')
    return result


def extract(photo,usable,stocks,layout):
    rgb=np.asarray(photo.convert('RGB'));patches={};details=[]
    for row in layout:
        stock=stocks[row['id']];inverse=np.linalg.inv(stock['plane'])
        for p in row['placements']:
            x,y=p['x_cm'],p['y_cm'];w,h=p['width_cm'],p['height_cm']
            count_w=max(2,min(1200,round(w*6)));count_h=max(2,min(1200,round(h*6)))
            yy,xx=np.indices((count_h,count_w))
            cm=np.column_stack([(x+(xx.ravel()+.5)/count_w*w)+stock['low'][0],
                                (y+(yy.ravel()+.5)/count_h*h)+stock['low'][1]])
            pixels=calibration.transform(cm,inverse).reshape(count_h,count_w,2).astype('float32')
            mx,my=pixels[:,:,0],pixels[:,:,1]
            valid=cv2.remap((usable&stock['mask']).astype('uint8'),mx,my,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT)
            if not valid.all():raise ValueError('A placement samples outside confirmed usable fabric; move it inward or regenerate')
            patch=Image.fromarray(cv2.remap(rgb,mx,my,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT))
            if p['rotated']:patch=patch.transpose(Image.Transpose.ROTATE_90)
            patches[p['piece_id']]=patch
            corners=np.array([[x,y],[x+w,y],[x+w,y+h],[x,y+h]])+stock['low']
            quad=calibration.transform(corners,inverse).tolist()
            details.append(dict(**p,stock_id=row['id'],photo_quad=quad,patch_key='patch_'+p['piece_id'].replace(':','_')))
    return patches,details,panel_map(layout)


def photo_map(photo, patches):
    """Project each verified cut boundary onto the original garment photograph."""
    width, height = photo.size
    photo = photo.convert('RGBA')
    photo.thumbnail((1100, 1100))
    scale = np.array([photo.width / width, photo.height / height])
    layer = Image.new('RGBA', photo.size)
    draw = ImageDraw.Draw(layer)
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)
    for patch in patches:
        quad = (np.array(patch['photo_quad']) * scale).astype(np.float32)
        transform = cv2.getPerspectiveTransform(square, quad)
        points = calibration.transform(np.asarray(patch.get('cut_outline', square), dtype=float), transform)
        boundary = [tuple(point) for point in points]
        draw.polygon(boundary, fill=(204, 255, 0, 115), outline='#283c0d', width=2)
        x, y = quad.mean(axis=0)
        label = 'P' + patch['piece_id']
        left, top, right, bottom = draw.textbbox((x, y), label, anchor='mm')
        draw.rounded_rectangle((left-4, top-3, right+4, bottom+3), radius=3, fill='#ccff00')
        draw.text((x, y), label, fill='#101313', anchor='mm')
    return Image.alpha_composite(photo, layer).convert('RGB')


def panel_map(layout):
    """Draw placements in the saved source-panel coordinate system, without photo pixels."""
    if not layout:raise ValueError('No source panels to map')
    columns=2;cell_w,cell_h=480,380
    image=Image.new('RGB',(columns*cell_w,math.ceil(len(layout)/columns)*cell_h+35),'white')
    draw=ImageDraw.Draw(image)
    draw.text((16,10),'SAVED SOURCE PANELS | target placements and excluded areas',fill='#263b30')
    scale=min(430/max(s['width_cm'] for s in layout),300/max(s['height_cm'] for s in layout))
    for i,stock in enumerate(layout):
        left=(i%columns)*cell_w+20;top=(i//columns)*cell_h+65
        w,h=stock['width_cm']*scale,stock['height_cm']*scale
        x=left+(430-w)/2
        def points(outline):
            return [(x+u*w,top+v*h) for u,v in outline]
        draw.text((left,top-22),stock['id']+' - '+stock.get('name',stock['source_id']),fill='#263b30')
        draw.polygon(points(stock['outline']),fill='#d9e2e8',outline='#6c8495',width=2)
        for hole in stock.get('holes',[]):
            draw.polygon(points(hole),fill='white',outline='#a84c59',width=2)
        for p in stock['placements']:
            px,py=x+p['x_cm']*scale,top+p['y_cm']*scale
            pw,ph=p['width_cm']*scale,p['height_cm']*scale
            outline=p.get('cut_outline',[[0,0],[1,0],[1,1],[0,1]])
            draw.polygon([(px+u*pw,py+v*ph) for u,v in outline],fill='#ccff00',outline='#4e6a16',width=2)
            if pw>25 and ph>12:draw.text((px+3,py+2),'P'+p['piece_id'],fill='#20320d')
        draw.text((left,(i//columns+1)*cell_h+25),f"{stock['width_cm']:.1f} x {stock['height_cm']:.1f} cm",fill='#263b30')
    return image


def patch_sheet(patches,product):
    items=[]
    for i,p in enumerate(product['pieces'],1):
        for q in range(1,p['quantity']+1):items.append((f'{i}:{q}',p))
    sheet=Image.new('RGB',(1000,math.ceil(len(items)/3)*330+45),'white');draw=ImageDraw.Draw(sheet)
    draw.text((20,15),'ACTUAL EXTRACTED PANELS | reviewed visible fabric only',fill='#17261f')
    scale=min(260/max(p['width_cm'] for _,p in items),230/max(p['height_cm'] for _,p in items))
    for n,(key,p) in enumerate(items):
        x=20+(n%3)*330;y=55+(n//3)*330;w=max(1,round(p['width_cm']*scale));h=max(1,round(p['height_cm']*scale))
        im=patches[key].resize((w,h),Image.Resampling.LANCZOS);sheet.paste(im,(x+(280-w)//2,y))
        draw.text((x,y+240),'P'+key+' '+p['name'],fill='#17261f')
        draw.text((x,y+263),f"{p['width_cm']:g} x {p['height_cm']:g} cm (cut)",fill='#17261f')
    return sheet
