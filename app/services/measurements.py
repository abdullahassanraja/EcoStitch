"""Visible fabric measurements and disjoint, approximate garment regions."""
import cv2
import numpy as np
from app.services import calibration, landmarks, local_store, panel_generator, segmentation


def part_masks(mask, points, category):
    p={v['name']:v for v in points};h,w=mask.shape
    regions={}; remaining=mask.copy()
    if category=='trousers':
        c=p['crotch'];split=int(round(c['y']));center=int(round(c['x']))
        a=np.zeros_like(mask);a[split:,:center]=True;regions['left_leg']=remaining&a;remaining&=~a
        a[:]=False;a[split:,center:]=True;regions['right_leg']=remaining&a;remaining&=~a
        regions['waist_and_seat']=remaining
    else:
        if 'sleeve_edge_L' in p:
            for side,upper,edge in [('left','upper_L','sleeve_edge_L'),('right','upper_R','sleeve_edge_R')]:
                anchor=p[upper];end=p[edge];cx=anchor['x'];cy=min(h-1,max(anchor['y'],end['y'])+.1*h)
                a=np.zeros((h,w),'uint8')
                poly=np.array([[0 if side=='left' else w-1,0],[cx,0],[cx,cy],[0 if side=='left' else w-1,cy]],'int32')
                cv2.fillPoly(a,[poly],1);regions[side+'_sleeve']=remaining&(a>0);remaining&=~(a>0)
        regions['body']=remaining
    return {k:v for k,v in regions.items() if v.any()}


def calculate(image, mask, points, category, garment_type, size_label, mode='quick',
              manual=None, plane_confirmed=False):
    x0,y0,x1,y1=landmarks.bounds(mask);width=max(1,x1-x0);height=max(1,y1-y0)
    calibration_info=None
    if mode=='accurate':
        calibration_info=calibration.detect(image,mask,plane_confirmed)
        matrix=np.asarray(calibration_info['homography'])
        basis='calibrated_planar_estimate'
    elif mode in ('quick','manual'):
        if mode=='quick':
            row=next((r for r in local_store.size_chart(garment_type) if r['size_label']==size_label),None)
            if row is None:raise ValueError('Size template unavailable')
            dims=row['dimensions'];target_w=dims['panel_width_cm'];target_h=dims['panel_height_cm']
            if garment_type=='maxi_dress':
                skirt=next(p for p in panel_generator.generate_panels_for_garment(garment_type,size_label) if p['id']=='B1')
                target_h+=skirt['dimensions_cm']['height']
            basis='approximate_standard_size_template'
        else:
            if not manual or set(manual)!={'width_cm','height_cm'}:
                raise ValueError('Enter overall flat width and height in centimeters')
            target_w,target_h=manual['width_cm'],manual['height_cm']
            if not np.isfinite([target_w,target_h]).all() or not (1<=target_w<=400 and 1<=target_h<=400):
                raise ValueError('Manual dimensions must be between 1 and 400 cm')
            basis='manual_dimensions_with_estimated_region_geometry'
        matrix=np.diag([target_w/width,target_h/height,1.])
        calibration_info=dict(homography=matrix.tolist(),manual_dimensions=manual if mode=='manual' else None,
            template_size=size_label if mode=='quick' else None,template_garment_type=garment_type if mode=='quick' else None)
        if mode=='quick' and garment_type=='maxi_dress':
            calibration_info['template_scope']='full_dress'
    else:raise ValueError('Unknown measurement mode')
    xy=calibration.transform([[p['x'],p['y']] for p in points],matrix)
    named={p['name']:v for p,v in zip(points,xy)}
    def distance(a,b):return round(float(np.linalg.norm(named[a]-named[b])),2)
    if category=='trousers':
        dims=dict(flat_waist_width_cm=distance('waist_L','waist_R'),
            left_outseam_cm=distance('waist_L','leg_L_outer_hem'),
            right_outseam_cm=distance('waist_R','leg_R_outer_hem'),
            left_inseam_cm=distance('crotch','leg_L_inner_hem'),right_inseam_cm=distance('crotch','leg_R_inner_hem'))
    else:
        dims=dict(upper_width_cm=distance('upper_L','upper_R'),hem_width_cm=distance('hem_L','hem_R'),
            length_cm=distance('neck_center','hem_center'))
        if 'sleeve_edge_L' in named:
            dims.update(left_sleeve_cm=distance('upper_L','sleeve_edge_L'),right_sleeve_cm=distance('upper_R','sleeve_edge_R'))
    regions=[]
    for name,region in part_masks(mask,points,category).items():
        geometry=segmentation.geometry(region)
        polygons=[calibration.transform(poly,matrix).round(4).tolist() for poly in geometry['polygons']]
        regions.append(dict(name=name,polygons_px=geometry['polygons'],holes_px=geometry['holes'],
            polygons_cm=polygons,holes_cm=[calibration.transform(poly,matrix).round(4).tolist() for poly in geometry['holes']],
            visible_area_cm2=round(calibration.area_cm2(region,matrix),2),estimated_region=True))
    return dict(mode=mode,basis=basis,dimensions_cm=dims,calibration=calibration_info,
        visible_area_cm2=round(calibration.area_cm2(mask,matrix),2),parts=regions,
        approximate=mode!='accurate',physical_accuracy_verified=False,
        limitations=['Only visible segmented fabric is counted; no doubling for back layers.',
            'Regions and landmarks are image anchors, not verified tailoring seams.',
            'Flat garments and correct masks are required; folds and occlusion invalidate physical interpretation.'])


def source_panels(confirmed):
    """Adapt only observed regions to the existing panel contract; never synthesize a back layer."""
    result=[]
    value=confirmed['measurements'];parts=value['parts']
    for index,part in enumerate(parts):
        polygons=[np.asarray(p,float) for p in part['polygons_cm'] if len(p)>=3]
        if not polygons:continue
        polygon=max(polygons,key=lambda p:abs(cv2.contourArea(p.astype('float32'))))
        low=polygon.min(axis=0);span=polygon.max(axis=0)-low
        if (span<=0).any():continue
        dimensions=dict(width=round(float(span[0]),3),height=round(float(span[1]),3))
        result.append(dict(id='V'+str(index+1),name='Visible '+part['name'].replace('_',' '),shape='polygon',
            dimensions_cm=dimensions,dimensions_in={k:round(v/2.54,2) for k,v in dimensions.items()},
            normalized_rect=dict(x=.08+(index%2)*.48,y=.05+(index//2)*.3,w=.38,h=.24),
            color=['#7BAA53','#4E8C86','#BC9B58'][index%3],
            outline=((polygon-low)/span).tolist(),area_cm2=part['visible_area_cm2'],quantity=1,
            holes=[((np.asarray(hole)-low)/span).tolist() for hole in part['holes_cm']],
            visible_polygons_cm=part['polygons_cm'],holes_cm=part['holes_cm'],
            measurement_basis=value['basis'],measurement_confirmation_id=confirmed['id'],
            notes='Observed region only; estimated boundaries. Verify seams and holes before cutting.'))
    if not result:raise ValueError('No measurable visible regions; correct the segmentation and landmarks')
    return result
