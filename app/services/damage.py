"""Damage masks and visible usable geometry, all anchored to the confirmed garment."""
import base64
import io
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from app.services import calibration,measurements,model03_client,segmentation

CONFIG=json.loads((Path(__file__).resolve().parents[2]/'config/model03/inference_config.json').read_text())
CLASSES=tuple(CONFIG['classes'].values())


def encode(mask):
    return base64.b64encode(segmentation.png(Image.fromarray(mask.astype('uint8')*255))).decode()


def decode(masks,garment_mask):
    if set(masks)-set(CLASSES):raise ValueError('Unsupported damage class')
    size=(garment_mask.shape[1],garment_mask.shape[0])
    return {name:segmentation.decode_mask(value,size,allow_empty=True)&garment_mask for name,value in masks.items()}


def predict(path,mask):
    try:
        raw=model03_client.client.predict(path)
        if (raw['width'],raw['height'])!=(mask.shape[1],mask.shape[0]):raise ValueError('Damage coordinates mismatch')
        raw_masks={k:segmentation.decode_mask(v,(mask.shape[1],mask.shape[0]),allow_empty=True) for k,v in raw['masks'].items()}
        clipped=decode(raw['masks'],mask)
        metadata=dict(available=True,detections=raw['detections'],warnings=[])
    except Exception:
        clipped,raw_masks={},{}
        metadata=dict(available=False,detections=[],warnings=['AI inspection unavailable. Inspect the garment and add damage manually.'])
    metadata.update(model_sha256=CONFIG['weights_sha256'],requires_confirmation=True,
        coordinate_system='original_image_pixels',inspection_note='AI-assisted inspection can miss damage and produce false alarms. A clean result is not a guarantee.')
    return metadata,clipped,raw_masks


def union(masks,shape):
    combined=np.zeros(shape,bool)
    for value in masks.values():combined|=value
    return combined


def expand(mask,garment,matrix,clearance_cm):
    if not np.isfinite(clearance_cm) or not 0<=clearance_cm<=5:raise ValueError('Clearance must be between 0 and 5 cm')
    if not mask.any() or clearance_cm==0:return mask&garment
    y,x=np.where(garment)
    corners=calibration.transform([[x.min(),y.min()],[x.max(),y.min()],[x.max(),y.max()],[x.min(),y.max()]],matrix)
    low=corners.min(axis=0);span=corners.max(axis=0)-low
    resolution=10.;padding=int(np.ceil(clearance_cm*resolution))+3
    size=np.ceil(span*resolution).astype(int)+2*padding+2
    if (size>4096).any() or (size<1).any():raise ValueError('Calibrated image is too large for clearance calculation')
    offset=np.array([[resolution,0,-low[0]*resolution+padding],[0,resolution,-low[1]*resolution+padding],[0,0,1.]])
    warp=offset@np.asarray(matrix)
    plane=cv2.warpPerspective(mask.astype('uint8'),warp,tuple(size),flags=cv2.INTER_NEAREST)
    radius=int(np.ceil(clearance_cm*resolution))
    plane=cv2.dilate(plane,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1)))
    expanded=cv2.warpPerspective(plane,np.linalg.inv(warp),(mask.shape[1],mask.shape[0]),flags=cv2.INTER_NEAREST)>0
    return (expanded|mask)&garment


def calculate(garment_mask,class_masks,measurement,category,clearance_cm):
    matrix=measurement['measurements']['calibration']['homography']
    combined=union(class_masks,garment_mask.shape)&garment_mask
    excluded=expand(combined,garment_mask,matrix,clearance_cm)
    usable=garment_mask&~excluded
    parts=[]
    for name,region in measurements.part_masks(garment_mask,measurement['points'],category).items():
        remaining=region&usable;geo=segmentation.geometry(remaining)
        parts.append(dict(name=name,polygons_px=geo['polygons'],holes_px=geo['holes'],
            polygons_cm=[calibration.transform(p,matrix).round(4).tolist() for p in geo['polygons']],
            holes_cm=[calibration.transform(p,matrix).round(4).tolist() for p in geo['holes']],
            visible_area_cm2=round(calibration.area_cm2(remaining,matrix),2),estimated_region=True))
    result=dict(clearance_cm=clearance_cm,clearance_resolution_cm=.1,measurement_mode=measurement['measurements']['mode'],
        measurement_basis=measurement['measurements']['basis'],visible_garment_area_cm2=round(calibration.area_cm2(garment_mask,matrix),2),
        damage_union_area_cm2=round(calibration.area_cm2(combined,matrix),2),
        excluded_with_clearance_cm2=round(calibration.area_cm2(excluded,matrix),2),
        visible_usable_area_cm2=round(calibration.area_cm2(usable,matrix),2),parts=parts,
        physical_accuracy_verified=False,no_damage_guarantee=False)
    return result,combined,excluded,usable


def asset_bytes(image,masks,raw_masks=None):
    combined=union(masks,(image.height,image.width));overlay=np.array(image).copy()
    overlay[combined]=(overlay[combined]*.45+np.array([255,65,65])*.55).astype('uint8')
    content={'damage_union':segmentation.png(Image.fromarray(combined.astype('uint8')*255)),
        'damage_overlay':segmentation.png(Image.fromarray(overlay))}
    for name,mask in masks.items():content['damage_'+name]=segmentation.png(Image.fromarray(mask.astype('uint8')*255))
    for name,mask in (raw_masks or {}).items():content['raw_'+name]=segmentation.png(Image.fromarray(mask.astype('uint8')*255))
    return content
