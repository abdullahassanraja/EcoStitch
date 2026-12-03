"""Photo-space cut previews. Pixels are partitioned, never tiled into templates.

Cut positions are silhouette-based suggestions, not recovered sewing seams.
Only the photographed side is represented; hidden/back pieces are not invented.
"""
import hashlib
import io
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PHOTO_PREVIEW_VERSION = 3
CUT_KEYS = {'body_left','body_right','waist_split','waistband_split','leg_split'}


def validate_cuts(cuts):
    cuts = cuts or {}
    if set(cuts)-CUT_KEYS:
        raise ValueError('Unknown photo cut setting')
    for value in cuts.values():
        if not math.isfinite(value) or not .02 <= value <= .98:
            raise ValueError('Photo cut positions must be between 2% and 98%')
    if cuts.get('body_left',.2)+.1 >= cuts.get('body_right',.8):
        raise ValueError('Body edges must leave at least 10% of the photo width')
    return cuts


def _runs(row):
    padded=np.pad(row.astype(np.int8),(1,1))
    starts=np.flatnonzero(np.diff(padded)==1)
    ends=np.flatnonzero(np.diff(padded)==-1)
    return [(int(a),int(b)) for a,b in zip(starts,ends) if b-a>=2]


def split_photo_regions(image_bytes, garment_type, cuts=None):
    validate_cuts(cuts)
    source=Image.open(io.BytesIO(image_bytes)).convert('RGBA')
    box=source.getchannel('A').getbbox()
    if not box:
        raise ValueError('No visible garment pixels were found')
    source=source.crop(box)
    rgba=np.array(source)
    alpha=rgba[:,:,3]
    foreground=alpha>0
    h,w=alpha.shape
    if w<2 or h<2:
        raise ValueError('The garment photo is too small')
    # Use the central foreground run where sleeve/body gaps are visible.
    body_edges=[]; separated_rows=[]; left_gaps={}; right_gaps={}
    for row_y in range(int(h*.22),max(int(h*.23),int(h*.55))):
        runs=_runs(alpha[row_y]>32)
        central=next(((a,b) for a,b in runs if a<=w/2<b),None)
        if central and len(runs)>=2 and central[1]-central[0]>=w*.2:
            body_edges.append(central);separated_rows.append(row_y)
    for row_y in range(int(h*.14),h):
        runs=_runs(alpha[row_y]>32)
        middle=next((i for i,(a,b) in enumerate(runs) if a<=w/2<b),None)
        if middle is None:continue
        if middle>0:left_gaps[row_y]=(runs[middle-1][1]+runs[middle][0])/2
        if middle+1<len(runs):right_gaps[row_y]=(runs[middle][1]+runs[middle+1][0])/2
    if body_edges:
        left=float(np.median([a for a,b in body_edges]))/w
        right=float(np.median([b for a,b in body_edges]))/w
    else:
        rows=[_runs(alpha[y]>32) for y in range(int(h*.5),max(int(h*.51),int(h*.75)))]
        central=[(a,b) for row in rows for a,b in row if a<=w/2<b]
        left=float(np.median([a for a,b in central]))/w if central else .25
        right=float(np.median([b for a,b in central]))/w if central else .75
    settings={'body_left':max(.02,min(.44,left)), 'body_right':min(.98,max(.56,right)),
              'waist_split':.40,'waistband_split':.12,'leg_split':.5}
    settings.update(cuts or {})
    validate_cuts(settings)
    yy,xx=np.indices((h,w)); labels=np.zeros((h,w),dtype=np.uint8)
    names={1:'Body · visible side',2:'Sleeve · photo left',3:'Sleeve · photo right',4:'Lower section · visible side'}
    offsets={1:(0,0),2:(-1,0),3:(1,0),4:(0,1)}
    if garment_type in ('pants','jeans'):
        band=int(h*settings['waistband_split']);middle=int(w*settings['leg_split'])
        labels[foreground & (yy<band)]=1
        labels[foreground & (yy>=band) & (xx<middle)]=2
        labels[foreground & (yy>=band) & (xx>=middle)]=3
        names={1:'Waist section · visible',2:'Leg · photo left',3:'Leg · photo right'}
        offsets={1:(0,-1),2:(-.6,.3),3:(.6,.3)}
    else:
        underarm=.32*h
        shoulder=.12*h
        fraction=np.clip((yy-shoulder)/max(1,underarm-shoulder),0,1)
        left_line=w*(settings['body_left']-.06*(1-fraction))
        right_line=w*(settings['body_right']+.06*(1-fraction))
        sleeve_end=h
        if garment_type=='maxi_dress':
            sleeve_end=max(h*settings['waist_split'], max(separated_rows,default=0)+h*.025)
        left_active=yy<sleeve_end;right_active=yy<sleeve_end
        # Follow actual gaps between sleeves and torso wherever visible. This keeps
        # complete photographed sleeves, including cuffs, instead of slicing slivers.
        for gaps,line,active,delta in ((left_gaps,left_line,left_active,settings['body_left']-max(.02,min(.44,left))),
                                      (right_gaps,right_line,right_active,settings['body_right']-min(.98,max(.56,right)))):
            if gaps:
                rows=sorted(gaps)
                anchors=[0,*rows]
                values=[line[0,0],*[gaps[y]+delta*w for y in rows]]
                interpolated=np.interp(np.arange(h),anchors,values)
                line[:,:]=interpolated[:,None]
                active[:,:]=yy<=rows[-1]
        labels[foreground]=1
        labels[foreground & (xx<left_line) & left_active]=2
        labels[foreground & (xx>=right_line) & right_active]=3
        if garment_type=='maxi_dress':
            labels[foreground & (labels==1) & (yy>=h*settings['waist_split'])]=4
            names[1]='Upper body · visible side';offsets[1]=(0,-.5)
    # Tiny fragments are retained with the body rather than shown as fake pieces.
    total=int(np.count_nonzero(foreground))
    for index in (2,3,4):
        if np.count_nonzero(labels==index)<max(2,total*.02):
            labels[labels==index]=1
    regions=[]
    for index in sorted(set(np.unique(labels))-{0}):
        mask=labels==index
        ys,xs=np.nonzero(mask)
        crop_box=(int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1)
        pixels=rgba.copy();pixels[:,:,3]=np.where(mask,alpha,0)
        piece=Image.fromarray(pixels,'RGBA').crop(crop_box)
        regions.append({'id':f'P{index}','name':names[int(index)],'bbox':list(crop_box),
                        'pixel_count':int(mask.sum()),'offset':offsets[int(index)],'image':piece})
    # Cut-line pixels are only where two foreground regions meet.
    edges=np.zeros((h,w),dtype=bool)
    vertical=(labels[:,1:]!=labels[:,:-1]) & (labels[:,1:]>0) & (labels[:,:-1]>0)
    horizontal=(labels[1:,:]!=labels[:-1,:]) & (labels[1:,:]>0) & (labels[:-1,:]>0)
    edges[:,1:]|=vertical;edges[1:,:]|=horizontal
    metadata={'renderer_version':PHOTO_PREVIEW_VERSION,'render_kind':'photo_regions',
        'photo_cuts':settings,'source_bbox':list(box),'source_size':[w,h],
        'visible_regions':[{k:v for k,v in region.items() if k not in ('image','offset')} for region in regions],
        'note':'Suggested photo-space cuts, not detected sewing seams. Back and hidden layers are not visible.'}
    metadata['cache_key']=hashlib.sha256(image_bytes+json.dumps([PHOTO_PREVIEW_VERSION,garment_type,settings],sort_keys=True).encode()).hexdigest()[:20]
    return source,regions,edges,metadata


def _font(size):
    for name in ('C:/Windows/Fonts/arial.ttf','DejaVuSans.ttf'):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default()


def render_photo_preview(image_bytes, garment_type, size_label='M', target_size=(1200,675), cuts=None):
    source,regions,edges,metadata=split_photo_regions(image_bytes,garment_type,cuts)
    cw,ch=target_size
    canvas=Image.new('RGBA',(cw,ch),'#F2F3F5');draw=ImageDraw.Draw(canvas)
    sx,sy=source.size
    draw.text((24,20),'Cut positions on your photo',font=_font(18),fill='#243A49')
    draw.text((int(cw*.4),20),'Photo panels · visible side',font=_font(22),fill='#173D2B')
    draw.text((int(cw*.4),51),f'{garment_type.replace("_"," ").title()} / {size_label}',font=_font(14),fill='#687683')
    original=source.copy()
    cut_line=np.zeros((sy,sx,4),dtype=np.uint8)
    cut_line[edges]=[194,246,32,230]
    original=Image.alpha_composite(original,Image.fromarray(cut_line,'RGBA'))
    scale=min(cw*.30/sx,(ch-180)/sy)
    original=original.resize((max(1,round(sx*scale)),max(1,round(sy*scale))),Image.Resampling.LANCZOS)
    canvas.alpha_composite(original,(round(cw*.18-original.width/2),round((ch-70-original.height)/2+35)))
    gap=max(14,min(sx,sy)*.15)
    placements=[]
    for region in regions:
        x,y,_,_=region['bbox'];dx,dy=region['offset']
        placements.append((region,x+dx*gap,y+dy*gap))
    left=min(x for r,x,y in placements);top=min(y for r,x,y in placements)
    right=max(x+r['image'].width for r,x,y in placements);bottom=max(y+r['image'].height for r,x,y in placements)
    area=(cw*.42,100,cw*.55,ch-215)
    scale=min(area[2]/max(1,right-left),area[3]/max(1,bottom-top))
    ox=area[0]+(area[2]-(right-left)*scale)/2;oy=area[1]+(area[3]-(bottom-top)*scale)/2
    for region,x,y in placements:
        piece=region['image'].resize((max(1,round(region['image'].width*scale)),max(1,round(region['image'].height*scale))),Image.Resampling.LANCZOS)
        px,py=round(ox+(x-left)*scale),round(oy+(y-top)*scale)
        shadow=Image.new('RGBA',piece.size,(10,20,28,0));shadow.putalpha(piece.getchannel('A').point(lambda a:round(a*.18)).filter(ImageFilter.GaussianBlur(3)))
        canvas.alpha_composite(shadow,(px+3,py+4));canvas.alpha_composite(piece,(px,py))
        draw.rounded_rectangle((px-2,py-18,px+28,py+1),radius=5,fill='white',outline='#D7DFE3')
        draw.text((px+3,py-16),region['id'],font=_font(12),fill='#203D2D')
    legend='  ·  '.join(f"{r['id']} {r['name'].replace(' · visible side','').replace(' · visible','')}" for r in regions)
    draw.text((24,ch-75),legend,font=_font(13),fill='#344C5A')
    draw.text((24,ch-48),'Approximate cut positions — adjust before cutting. Back pieces and hidden layers are not visible.',font=_font(14),fill='#697783')
    output=io.BytesIO();canvas.convert('RGB').save(output,format='PNG')
    return output.getvalue()
