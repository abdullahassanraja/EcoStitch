"""Class-specific image anchors with segmentation-aligned geometric fallback."""
import json
from pathlib import Path
import cv2
import numpy as np
from app.services import model02_client

CONFIG = Path(__file__).resolve().parents[2] / 'config/model02'
SCHEMA = json.loads((CONFIG / 'pose_schema.json').read_text())
TEMPLATES = json.loads((CONFIG / 'train_median_templates.json').read_text())
RAW_CLASSES = {'short_sleeve_top': ['1'], 'long_sleeve_top': ['2'], 'trousers': ['8'],
    'sleeved_dress': ['10', '11'], 'sleeveless_dress': ['12', '13']}


def bounds(mask):
    y, x = np.where(mask)
    if not len(x): raise ValueError('Confirmed mask is empty')
    return int(x.min()), int(y.min()), int(x.max()), int(y.max())


def snap(point, mask, pixels):
    x, y = point
    if 0 <= round(x) < mask.shape[1] and 0 <= round(y) < mask.shape[0] and mask[round(y), round(x)]:
        return [float(x), float(y)]
    nearest = pixels[np.argmin(((pixels - [x, y])**2).sum(axis=1))]
    return nearest.astype(float).tolist()


def predict(path, mask, category):
    if category not in RAW_CLASSES: raise ValueError('Unsupported landmark category')
    raw = RAW_CLASSES[category][0]
    x0, y0, x1, y1 = bounds(mask)
    contours, _ = cv2.findContours(mask.astype('uint8'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pixels = np.concatenate(contours).reshape(-1, 2)
    diagonal = max(1., float(np.hypot(x1-x0, y1-y0)))
    prediction, chosen, warnings = {}, None, []
    try:
        prediction = model02_client.client.predict(path)
        if (prediction['width'], prediction['height']) != (mask.shape[1], mask.shape[0]):
            raise ValueError('Pose coordinates differ from source image')
        candidates = []
        for detection in prediction['detections']:
            pose_id = str(detection['class_id'])
            candidate_raw = next((r for r in RAW_CLASSES[category] if str(SCHEMA['raw_to_pose_class'][r]) == pose_id), None)
            if candidate_raw is None: continue
            bx0, by0, bx1, by1 = detection['box']
            intersection = max(0, min(x1,bx1)-max(x0,bx0))*max(0,min(y1,by1)-max(y0,by0))
            union = (x1-x0)*(y1-y0)+max(0,bx1-bx0)*max(0,by1-by0)-intersection
            iou = intersection / max(1,union)
            if iou >= .3 and detection['confidence'] >= .25:
                candidates.append((iou*detection['confidence'], candidate_raw, detection))
        if candidates:
            _, raw, chosen = max(candidates, key=lambda row: row[0])
        else: warnings.append('No reliable matching pose; geometric anchors used.')
    except Exception:
        warnings.append('Pose unavailable; geometric anchors used.')
    points = []
    for slot, normalized in enumerate(TEMPLATES[raw]):
        if normalized is None: continue
        name = SCHEMA['slot_order'][slot]
        xy = [x0+normalized[0]*(x1-x0), y0+normalized[1]*(y1-y0)]
        confidence, source = None, 'geometric'
        if chosen and len(chosen['points']) == len(SCHEMA['slot_order']):
            candidate = chosen['points'][slot]
            if len(candidate) == 3 and np.isfinite(candidate).all() and candidate[2] >= .5:
                projected = snap(candidate[:2], mask, pixels)
                if np.linalg.norm(np.array(projected)-candidate[:2]) <= .05*diagonal:
                    xy, confidence, source = candidate[:2], float(candidate[2]), 'model02b'
        xy = snap(xy, mask, pixels)
        points.append(dict(name=name, x=xy[0], y=xy[1], confidence=confidence, source=source))
    return dict(points=points, raw_class=raw, original_model_output=prediction,
        warnings=warnings, coordinate_system='original_image_pixels',
        mapping_version=SCHEMA['version'], model_sha256=json.loads((CONFIG/'inference_config.json').read_text())['weights_sha256'])


def validate_points(points, original, mask):
    names = {p['name'] for p in original}
    if len(points) != len(names) or {p['name'] for p in points} != names:
        raise ValueError('Landmark names must match the class-specific mapping')
    for p in points:
        x, y = p['x'], p['y']
        if not np.isfinite([x,y]).all() or not (0 <= x < mask.shape[1] and 0 <= y < mask.shape[0]):
            raise ValueError('Landmark is outside the original image')
        if not mask[round(min(y,mask.shape[0]-1)), round(min(x,mask.shape[1]-1))]:
            raise ValueError('Place landmarks on the confirmed fabric mask')
    by_name = {p['name']:p for p in points}
    for left,right in [('waist_L','waist_R'),('upper_L','upper_R'),('hem_L','hem_R'),
                       ('leg_L_outer_hem','leg_L_inner_hem'),('leg_R_inner_hem','leg_R_outer_hem')]:
        if left in names and by_name[left]['x'] >= by_name[right]['x']:
            raise ValueError('Left/right landmarks cross; restore their image-space order')
    return [{**p, 'source': 'user' if any(o['name']==p['name'] and (o['x']!=p['x'] or o['y']!=p['y']) for o in original) else next(o['source'] for o in original if o['name']==p['name'])} for p in points]
