"""Aligned garment masks, quality checks, and the frozen rembg fallback."""
import base64
import io
from functools import lru_cache
import logging

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from app.services import model01_client
from app.services.inference_budget import serialized

logger = logging.getLogger(__name__)
STRATEGIES = ('auto', 'yolo_largest', 'rembg')
CATEGORIES = ('short_sleeve_top', 'long_sleeve_top', 'trousers', 'sleeved_dress', 'sleeveless_dress', 'other')


def read_image(raw):
    try:
        image = Image.open(io.BytesIO(raw))
        if image.width * image.height > 25_000_000:
            raise ValueError('Image exceeds 25 megapixels')
        image = ImageOps.exif_transpose(image).convert('RGB')
        image.load()
        return image
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid garment image') from exc


def png(image):
    output = io.BytesIO(); image.save(output, format='PNG')
    return output.getvalue()


def decode_mask(value, size, allow_empty=False):
    try:
        raw = base64.b64decode(value.split(',', 1)[-1], validate=True)
        if len(raw) > 10_000_000:
            raise ValueError('Mask exceeds 10 MB')
        mask = Image.open(io.BytesIO(raw))
        if mask.format != 'PNG':
            raise ValueError('Corrections must be PNG masks')
        if mask.size != size:
            raise ValueError('Mask dimensions must match the original image')
        mask = mask.convert('L')
        result = np.asarray(mask) > 127
        if not allow_empty and not result.any():
            raise ValueError('The garment mask is empty')
        return result
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid PNG mask') from exc


def geometry(mask):
    contours, hierarchy = cv2.findContours(mask.astype('uint8'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    polygons, holes = [], []
    if hierarchy is not None:
        for contour, relation in zip(contours, hierarchy[0]):
            if len(contour) < 3: continue
            points = cv2.approxPolyDP(contour, .5, True).reshape(-1, 2).tolist()
            (polygons if relation[3] == -1 else holes).append(points)
    return {'polygons': polygons, 'holes': holes, 'coordinate_system': 'original_image_pixels',
            'width': int(mask.shape[1]), 'height': int(mask.shape[0])}


def images(image, mask):
    rgba = image.convert('RGBA')
    alpha = Image.fromarray(mask.astype('uint8') * 255)
    rgba.putalpha(alpha)
    overlay = np.array(image).copy()
    overlay[mask] = (overlay[mask] * .6 + np.array([70, 210, 120]) * .4).astype('uint8')
    return {'mask': png(alpha), 'cutout': png(rgba), 'overlay': png(Image.fromarray(overlay))}


@lru_cache(maxsize=1)
def rembg_session():
    from rembg import new_session
    name = model01_client.frozen_config()['fallback'].split(':', 1)[1]
    return new_session(name, providers=['CPUExecutionProvider'])


@serialized
def rembg_mask(image):
    from rembg import remove
    return np.asarray(remove(image, session=rembg_session(), only_mask=True, post_process_mask=True)) > 127


def predict(path, strategy='auto'):
    if strategy not in STRATEGIES:
        raise ValueError('Unknown segmentation strategy')
    image = read_image(path.read_bytes())
    reasons, raw_prediction = [], None
    mask = None
    if strategy != 'rembg':
        try:
            raw_prediction = model01_client.client.predict(path, strategy)
            if raw_prediction.get('mask_png'):
                mask = decode_mask(raw_prediction['mask_png'], image.size)
                area = float(mask.mean())
                if area < .005 or area > .98: reasons.append('implausible_mask_area')
                if (raw_prediction.get('confidence') or 0) < .5: reasons.append('low_confidence')
                if not np.isfinite(raw_prediction.get('confidence') or 0): reasons.append('invalid_confidence')
                if raw_prediction.get('category') not in segmentation_categories(): reasons.append('unsupported_prediction')
                if raw_prediction.get('count', 0) > 1: reasons.append('multiple_garments')
            else:
                reasons.append('no_supported_garment_detected')
        except Exception:
            logger.warning('Model 01 unavailable; offering rembg for manual review', exc_info=True)
            reasons.append('model_unavailable')
    model_mask = mask
    fallback = mask is None or bool(reasons) or strategy == 'rembg'
    if fallback:
        mask = rembg_mask(image)
        if mask.shape != (image.height, image.width):
            raise ValueError('Fallback mask is not aligned with the original image')
        if not mask.any():
            raise ValueError('No foreground found; try a clearer photo')
        reasons.append('fallback_requires_category_and_mask_review')
    category = raw_prediction.get('category') if raw_prediction else None
    result = dict(category=category, confidence=raw_prediction.get('confidence') if raw_prediction else None,
        strategy=strategy, method='rembg:' + model01_client.frozen_config()['fallback'].split(':', 1)[1] if fallback else 'yolo11n-seg',
        review_reasons=reasons, requires_confirmation=True, fallback=fallback,
        model_prediction={k:v for k,v in (raw_prediction or {}).items() if k != 'mask_png'}, **geometry(mask))
    return result, images(image, mask), png(Image.fromarray(model_mask.astype('uint8') * 255)) if model_mask is not None else None


def segmentation_categories():
    return set(model01_client.classes().values())
