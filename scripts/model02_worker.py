"""Frozen Model 02B JSON-lines worker, original-image coordinates."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser()
    for key in ('weights', 'config', 'mapping'):
        parser.add_argument('--'+key, required=True)
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    schema = json.loads(Path(args.mapping).read_text())
    weights = Path(args.weights).resolve()
    if hashlib.sha256(weights.read_bytes()).hexdigest() != config['weights_sha256']:
        raise ValueError('Model 02B checksum mismatch')
    with contextlib.redirect_stdout(sys.stderr):
        from ultralytics import YOLO
        import torch
        from PIL import Image
        torch.set_num_threads(2)
        os.chdir(weights.parent)
        model = YOLO(weights.name)
        if model.names != {int(k): v for k, v in schema['pose_class_names'].items()}:
            raise ValueError('Model 02B class mapping mismatch')
        if list(model.model.kpt_shape) != schema['kpt_shape']:
            raise ValueError('Model 02B landmark shape mismatch')
    for line in sys.stdin:
        try:
            request = json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                photo = Image.open(request['image']).convert('RGB')
                result = model.predict(photo, imgsz=config['image_size'],
                    conf=config['confidence_threshold'], device='cpu', verbose=False)[0]
            detections = []
            if result.keypoints is not None:
                for box, points in zip(result.boxes, result.keypoints.data.cpu().numpy()):
                    detections.append(dict(class_id=int(box.cls[0]), confidence=float(box.conf[0]),
                        box=box.xyxy[0].cpu().tolist(), points=points.tolist()))
            print(json.dumps(dict(width=photo.width, height=photo.height, detections=detections)), flush=True)
        except Exception as exc:
            print(json.dumps({'error': type(exc).__name__+': '+str(exc)}), flush=True)


if __name__ == '__main__':
    main()
