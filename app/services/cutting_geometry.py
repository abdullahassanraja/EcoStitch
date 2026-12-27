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
    rgb=np.asarray(photo.convert('RGB'));patches={};details=[];overlay=photo.convert('RGBA')
    tint=Image.new('RGBA',photo.size);draw=ImageDraw.Draw(tint)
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
            quad=calibration.transform(corners,inverse).tolist();draw.polygon([tuple(v) for v in quad],fill=(190,255,0,75),outline=(75,110,0,255),width=2)
            center=np.mean(quad,axis=0);draw.text(tuple(center),'P'+p['piece_id'],fill='#101313',stroke_width=1,stroke_fill='white')
            details.append(dict(**p,stock_id=row['id'],photo_quad=quad,patch_key='patch_'+p['piece_id'].replace(':','_')))
    return patches,details,Image.alpha_composite(overlay,tint).convert('RGB')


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
