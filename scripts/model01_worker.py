"""Persistent CPU-only YOLO worker. Standard input/output carry JSON lines."""
import argparse
import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--weights', required=True)
    parser.add_argument('--config', required=True)
    parser.add_argument('--mapping', required=True)
    args = parser.parse_args()
    with open(args.config) as source:
        config = json.load(source)
    with open(args.mapping) as source:
        names = {int(k): v for k, v in json.load(source)['shape_names'].items()}
    with open(args.weights, 'rb') as source:
        if hashlib.sha256(source.read()).hexdigest() != config['weights_sha256']:
            raise ValueError('Weight checksum mismatch')
    with contextlib.redirect_stdout(sys.stderr):
        import numpy as np
        import torch
        from PIL import Image
        from ultralytics import YOLO
        torch.set_num_threads(2)
        # Ultralytics sanitizes apostrophes in string paths. Keep its model path relative.
        weights = Path(args.weights).resolve()
        os.chdir(weights.parent)
        model = YOLO(weights.name)
        if model.names != names:
            raise ValueError('Model class mapping differs from frozen mapping')
    for line in sys.stdin:
        try:
            request = json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                image = Image.open(request['image']).convert('RGB')
                result = model.predict(image, imgsz=config['image_size'],
                    conf=config['confidence_threshold'], retina_masks=config['retina_masks'],
                    device='cpu', verbose=False)[0]
            detections = []
            if result.masks is not None:
                masks = result.masks.data.cpu().numpy()
                if tuple(masks.shape[1:]) != tuple(result.orig_shape):
                    raise ValueError('Mask is not in original image coordinates')
                for i, mask in enumerate(masks):
                    detections.append(dict(index=i, class_id=int(result.boxes.cls[i]),
                        confidence=float(result.boxes.conf[i]), area=int((mask > .5).sum())))
                key = 'area' if request.get('strategy') == 'yolo_largest' else 'confidence'
                chosen = max(detections, key=lambda row: row[key])
                mask = Image.fromarray((masks[chosen['index']] > .5).astype('uint8') * 255)
                output = io.BytesIO(); mask.save(output, format='PNG')
                response = dict(category=names[chosen['class_id']], confidence=chosen['confidence'],
                    mask_png=base64.b64encode(output.getvalue()).decode(), count=len(detections),
                    width=result.orig_shape[1], height=result.orig_shape[0], detections=detections)
            else:
                response = dict(category=None, confidence=None, count=0, mask_png=None)
            print(json.dumps(response), flush=True)
        except Exception as exc:
            print(json.dumps({'error': type(exc).__name__ + ': ' + str(exc)}), flush=True)


if __name__ == '__main__':
    main()
