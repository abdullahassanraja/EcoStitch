"""Template-guided partitions of observed fabric. Masks remain authoritative."""
import cv2
import numpy as np
from PIL import Image
from app.services import calibration, segmentation

VERSION = 1
COLORS = ['#63baac', '#e5b867', '#a2ba70', '#bb98d2']
TEMPLATES = {
    'short_sleeve_top': [('V1', 'Sleeve A'), ('V2', 'Sleeve B'), ('V3', 'Body')],
    'long_sleeve_top': [('V1', 'Sleeve A'), ('V2', 'Sleeve B'), ('V3', 'Body')],
    'trousers': [('V1', 'Leg A'), ('V2', 'Leg B'), ('V3', 'Upper Section')],
    'sleeved_dress': [('V1', 'Sleeve A'), ('V2', 'Sleeve B'), ('V3', 'Bodice'), ('V4', 'Skirt')],
    'sleeveless_dress': [('V1', 'Bodice'), ('V2', 'Skirt')],
}


def frame(mask, points, category):
    """Use reviewed longitudinal anchors, otherwise an explicit image-axis fallback."""
    ys, xs = np.where(mask)
    if not len(xs): raise ValueError('Confirmed garment mask is empty')
    p = {v['name']: np.array([v['x'], v['y']], float) for v in points
         if np.isfinite([v['x'], v['y']]).all()}
    reliable = {v['name'] for v in points if v.get('source') in ('user', 'model02b')}
    top, bottom = ('neck_center', 'hem_center')
    if category == 'trousers':
        if {'waist_L', 'waist_R'} <= p.keys(): p['top'] = (p['waist_L'] + p['waist_R']) / 2
        hems = [p[n] for n in ('leg_L_outer_hem', 'leg_L_inner_hem', 'leg_R_inner_hem', 'leg_R_outer_hem') if n in p]
        if hems: p['bottom'] = np.mean(hems, axis=0)
        top, bottom = 'top', 'bottom'
        anchors_ok = {'waist_L', 'waist_R'} <= reliable and any(n.startswith('leg_') for n in reliable)
    else: anchors_ok = {top, bottom} <= reliable
    fallback = not anchors_ok or top not in p or bottom not in p
    origin = p.get(top, np.array([(xs.min()+xs.max())/2, ys.min()]))
    axis = p.get(bottom, np.array([(xs.min()+xs.max())/2, ys.max()])) - origin
    if fallback or np.linalg.norm(axis) < .2 * np.hypot(np.ptp(xs), np.ptp(ys)):
        origin = np.array([(xs.min()+xs.max())/2, ys.min()]); axis = np.array([0., max(1, np.ptp(ys))]); fallback = True
    length = np.linalg.norm(axis); vertical = axis / length
    lateral = np.array([vertical[1], -vertical[0]])
    if lateral[0] < 0: lateral = -lateral
    return p, origin, lateral, vertical, length, fallback


def partition(mask, points, category):
    if category not in TEMPLATES: raise ValueError('Unsupported panel category')
    p, origin, lateral, vertical, length, fallback = frame(mask, points, category)
    reliable = {v['name'] for v in points if v.get('source') in ('user', 'model02b')}
    yy, xx = np.indices(mask.shape); delta = np.stack([xx-origin[0], yy-origin[1]], axis=-1)
    u = delta @ lateral; v = delta @ vertical
    labels = np.zeros(mask.shape, 'uint8')
    if category == 'trousers':
        crotch = p.get('crotch', origin + vertical * length * .30) if 'crotch' in reliable else origin + vertical * length * .30
        if 'crotch' not in reliable: fallback = True
        level = float((crotch-origin) @ vertical)
        if not .12*length < level < .65*length: level = .30*length; fallback = True
        center = float((crotch-origin) @ lateral)
        labels[:] = 3; labels[(v >= level) & (u < center)] = 1; labels[(v >= level) & (u >= center)] = 2
    else:
        dress = category.endswith('dress')
        labels[:] = 3 if category != 'sleeveless_dress' else 1
        if dress: labels[v >= length*.43] = 4 if category == 'sleeved_dress' else 2
        if category != 'sleeveless_dress':
            # Shoulder-to-underarm template cuts rotate with the reviewed body axis.
            # Width follows the actual lower torso silhouette; no rectangular fabric is added.
            torso = mask & (v > length*.80) & (v < length*.95)
            half = max(1., float(np.percentile(np.abs(u[torso]), 90))) if torso.any() else max(1., float(np.ptp(u[mask]))*.26)
            if {'upper_L','upper_R'} <= reliable:
                # Hanging sleeves and flared skirts must not widen the armhole template.
                half = max(1., abs(float((p['upper_R']-p['upper_L']) @ lateral))*.525)
            contours, _ = cv2.findContours(mask.astype('uint8'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            concave = []
            for contour in contours:
                if len(contour) < 4: continue
                hull = cv2.convexHull(contour, returnPoints=False)
                try: defects = cv2.convexityDefects(contour, hull)
                except cv2.error: defects = None
                if defects is not None:
                    concave.extend(contour[d[0][2], 0].astype(float) for d in defects if d[0][3]/256 > length*.025)
            for index, side in enumerate(('L', 'R'), 1):
                sign = -1 if index == 1 else 1
                shoulder = p.get('upper_'+side, origin + sign*lateral*half*.8) if 'upper_'+side in reliable else origin + sign*lateral*half*.8
                if 'upper_'+side not in reliable or 'sleeve_edge_'+side not in reliable: fallback = True
                target = origin + vertical*length*.28 + lateral*sign*half
                candidates = [q for q in concave if .08*length < (q-origin)@vertical < .6*length and sign*((q-origin)@lateral) > half*.35]
                underarm = min(candidates, key=lambda q: np.linalg.norm(q-target)) if candidates else target
                # Degenerate or crossed shoulders use the same visible-geometry template.
                if sign*((shoulder-origin)@lateral) < half*.15:
                    shoulder = origin + lateral*sign*half*.8; fallback = True
                line = underarm-shoulder
                if np.linalg.norm(line) < 1: line = vertical
                cross = line[0]*(yy-shoulder[1])-line[1]*(xx-shoulder[0])
                probe = shoulder + lateral*sign*max(half, 1)
                direction = np.sign(line[0]*(probe[1]-shoulder[1])-line[1]*(probe[0]-shoulder[0])) or 1
                sleeve = (cross*direction > 0) & (sign*u > 0)
                # A sleeve cannot take the opposite hem or skirt from the body template.
                under_v = float((underarm-origin) @ vertical)
                if category == 'short_sleeve_top': sleeve &= v < max(under_v, length*.12)+length*.08
                else:
                    # Below the armhole, protect the torso corridor through the hem.
                    hem = p.get('hem_'+side, origin+vertical*length+lateral*sign*half)
                    under_u = max(half*.45, sign*float((underarm-origin)@lateral))
                    hem_u = max(half*.45, sign*float((hem-origin)@lateral))
                    width = under_u+(hem_u-under_u)*np.clip((v-under_v)/max(1,length-under_v),0,1)
                    sleeve &= (v < under_v) | (sign*u > width)
                labels[sleeve] = index
    result = {identifier: mask & (labels == i) for i, (identifier, _) in enumerate(TEMPLATES[category], 1)}
    return result, dict(template_version=VERSION, category=category, geometric_fallback=fallback,
        boundary_note='Suggested part boundaries, not detected seams. A/B follow image-side order, not anatomical sides.',
        dress_waist_estimated=category.endswith('dress'))


def validate(masks, usable, identifiers):
    if set(masks) != set(identifiers): raise ValueError('Part IDs must match the garment template')
    occupied = np.zeros_like(usable)
    for mask in masks.values():
        if mask.shape != usable.shape or (mask & ~usable).any(): raise ValueError('Parts must stay inside confirmed usable fabric')
        if (occupied & mask).any(): raise ValueError('Parts overlap; assign each fabric pixel once')
        occupied |= mask
    if not np.array_equal(occupied, usable): raise ValueError('Assign all visible usable fabric to exactly one part')


def plane_matrix(mask, points, category, matrix):
    _, origin, _, vertical, _, _ = frame(mask, points, category)
    axis = calibration.transform([origin, origin+vertical], matrix)
    direction = axis[1]-axis[0]; direction /= max(np.linalg.norm(direction), 1e-9)
    rotation = np.array([[direction[1], -direction[0], 0], [direction[0], direction[1], 0], [0, 0, 1.]])
    return rotation @ matrix


def components(mask, matrix):
    """Retain every disconnected contour and hole; do not simplify cutting geometry."""
    contours, hierarchy = cv2.findContours(mask.astype('uint8'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    result = []
    if hierarchy is None: return result
    for index, contour in enumerate(contours):
        if hierarchy[0, index, 3] != -1 or len(contour) < 3: continue
        polygon = calibration.transform(contour[:, 0], matrix)
        low = polygon.min(axis=0); span = polygon.max(axis=0)-low
        if (span <= 0).any(): continue
        holes = [calibration.transform(c[:, 0], matrix) for i, c in enumerate(contours)
                 if hierarchy[0, i, 3] == index and len(c) >= 3]
        result.append(dict(outline=((polygon-low)/span).tolist(),
            holes=[((hole-low)/span).tolist() for hole in holes],
            dimensions_cm=dict(width=float(span[0]), height=float(span[1]))))
    return result


def describe(image, garment_mask, masks, labels, measured, category):
    value = measured['measurements']; matrix = np.asarray(value['calibration']['homography'], float)
    plane = plane_matrix(garment_mask, measured['points'], category, matrix)
    panels = []; assets = {}
    for index, (identifier, mask) in enumerate(masks.items()):
        assets['part_'+identifier] = segmentation.png(Image.fromarray(mask.astype('uint8')*255))
        if not mask.any(): continue
        hull = cv2.convexHull(cv2.findNonZero(mask.astype('uint8')))[:, 0]
        xs, ys = hull[:, 0], hull[:, 1]
        # Pixel-cell corners determine extents. All views use this same physical plane.
        corners = np.concatenate([calibration.transform(np.column_stack([xs+dx, ys+dy]), plane) for dx, dy in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))])
        low = corners.min(axis=0); span = corners.max(axis=0)-low
        resolution = min(5., 1600 / max(span))
        # OpenCV addresses pixel centres; subtract half a destination cell.
        shift = np.array([[resolution, 0, -low[0]*resolution-.5], [0, resolution, -low[1]*resolution-.5], [0, 0, 1.]])
        size = tuple(np.maximum(1, np.ceil(span*resolution-1e-8).astype(int)))
        rgba = np.array(image.convert('RGBA')); rgba[:, :, 3] = mask.astype('uint8')*255
        texture = cv2.warpPerspective(rgba, shift @ plane, size, flags=cv2.INTER_NEAREST)
        assets['texture_'+identifier] = segmentation.png(Image.fromarray(texture))
        pieces = components(mask, plane)
        # Legacy consumers get all external loops in the common panel bounding frame.
        contours, hierarchy = cv2.findContours(mask.astype('uint8'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        outlines, holes = [], []
        if hierarchy is not None:
            for i, contour in enumerate(contours):
                if len(contour) < 3: continue
                loop = ((calibration.transform(contour[:, 0], plane)-low)/span).tolist()
                (outlines if hierarchy[0,i,3] == -1 else holes).append(loop)
        dimensions = dict(width=round(float(span[0]), 3), height=round(float(span[1]), 3))
        panels.append(dict(id=identifier, name=labels[identifier], shape='polygon', dimensions_cm=dimensions,
            dimensions_in={k:round(v/2.54, 2) for k,v in dimensions.items()},
            normalized_rect=dict(x=.05+index*.23, y=.1, w=.2, h=.7),
            color=COLORS[index % len(COLORS)], outline=max(outlines, key=len) if outlines else [],
            outlines=outlines, holes=holes, components=pieces, quantity=1,
            area_cm2=round(calibration.area_cm2(mask, matrix), 2), measurement_basis=value['basis'],
            measurement_mode=value['mode'], measurement_confirmation_id=measured['id'],
            geometry_version=VERSION, notes='Visible fabric only. Suggested boundaries require review; check seams and grain before cutting.'))
    if not panels: raise ValueError('No usable fabric remains after damage and clearance')
    return panels, assets
