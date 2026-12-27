"""Rebuild illustrative clothing prototypes from the existing V0-style outlines.

These are geometry prototypes, not graded or physically sewn/fit-validated patterns.
The 1 cm outward allowance is rasterized at 0.05 cm resolution.
"""
import json
import sys
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.services.pattern_view import outline, curve


def panel(name, kind, width, height, quantity=1, mirror=False):
    if kind=='vest_front':
        points=([[0,1],[.9,1],[1,.32]]+
                curve([1,.32],[.76,.28],[.75,.14],[.82,.03])[1:]+[[.48,0],[0,.42]])
    else:
        points=outline(kind,dict(width=width,height=height))
    points=np.asarray(points,float);points=(points-points.min(axis=0))/np.ptp(points,axis=0)
    pitch=.05;radius=round(1/pitch);pad=radius+3
    seam=points*[width/pitch,height/pitch]+pad
    mask=np.zeros((round(height/pitch)+2*pad+1,round(width/pitch)+2*pad+1),'uint8')
    cv2.fillPoly(mask,[np.round(seam).astype('int32')],255)
    mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1)))
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    contour=max(contours,key=cv2.contourArea)
    low=contour[:,0].min(axis=0);span=contour[:,0].max(axis=0)-low
    cut=cv2.approxPolyDP(contour,2.,True)[:,0].astype(float)
    normalized=lambda points:np.round((points-low)/span,6).tolist()
    return dict(name=name,label=name,shape=kind,finished_width_cm=width,finished_height_cm=height,
        width_cm=round(span[0]*pitch,3),height_cm=round(span[1]*pitch,3),quantity=quantity,
        seam_allowance_cm=1,seam_allowance_edges='all_edges',allow_rotate=False,mirror_pair=mirror,
        cut_outline=normalized(cut),seam_line=normalized(seam),
        seam_allowance_method='outward_raster_offset_0.05_cm',
        pattern_area_cm2=round(cv2.contourArea(cut.astype('float32'))*pitch*pitch,2))


def build():
    path=ROOT/'config/product_panels.json'
    library=json.loads(path.read_text(encoding='utf-8'))
    notice='Prototype geometry only. Body size, seam matching, openings and sewing fit require pattern-maker review; not a production-graded pattern.'
    requirements=dict(supported_appearances=['cotton','cotton_mixed','denim','polyester','viscose'],
        construction='Stable fabric suitable for the wearer; check stretch, thickness, grain, condition and comfort. '+notice,
        unknown_policy='conditional_manual_check')
    products=[
        dict(id='simple_shorts',name='Simple shorts',family='shorts',size_label='Small prototype',
             description='A small-size shorts prototype with front/back legs and a separate waistband.',
             pieces=[panel('Front leg pair','leg',22,30,2,True),panel('Back leg pair','leg_back',24,32,2,True),
                     dict(name='Waistband',label='Waistband',shape='rectangle',finished_width_cm=56,finished_height_cm=5,
                          width_cm=58,height_cm=7,seam_allowance_cm=1,seam_allowance_edges='all_edges',quantity=1,allow_rotate=True)],
             extras=['Elastic or drawstring; verify waist fit']),
        dict(id='child_shirt',name="Child's shirt",family='child_shirt',size_label='Small child prototype',
             description='A child-size shirt prototype with distinct front, back and sleeve panels.',
             pieces=[panel('Body front','body',24,30),panel('Body back','body_back',24,30),panel('Sleeve pair','sleeve',18,12,2,True)],
             extras=['Suitable opening/fastener; verify neck opening and sleeve/armhole seams']),
        dict(id='simple_vest',name='Simple vest',family='vest',size_label='Child prototype',
             description='An open-front child-size vest prototype. No lining or hidden fabric is assumed.',
             pieces=[panel('Front pair','vest_front',12,26,2,True),panel('Back','sleeveless_back',24,26)],
             extras=['Edge finishing or binding material; optional fasteners']),
    ]
    ids={p['id'] for p in products}
    for p in products:
        p.update(category='Clothing',version=3,template_basis='unvalidated_clothing_prototype',
                 prototype=True,pattern_notice=notice,fabric_requirements=requirements,
                 status='planned',recommendation_enabled=False)
    library.update(version=3,products=[p for p in library['products'] if p['id'] not in ids]+products)
    path.write_text(json.dumps(library,indent=2)+'\n',encoding='utf-8')
    print('Saved three explicitly labelled clothing prototypes; no physical fit validation claimed.')


if __name__=='__main__':build()
