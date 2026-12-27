"""Persistent frozen damage model; masks remain in original image coordinates."""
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
    parser=argparse.ArgumentParser()
    for name in ('weights','config','mapping'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();config=json.loads(Path(args.config).read_text());mapping=json.loads(Path(args.mapping).read_text())
    weights=Path(args.weights).resolve()
    if hashlib.sha256(weights.read_bytes()).hexdigest()!=config['weights_sha256']:raise ValueError('Damage checksum mismatch')
    with contextlib.redirect_stdout(sys.stderr):
        import numpy as np
        import torch
        from PIL import Image
        from ultralytics import YOLO
        torch.set_num_threads(2);os.chdir(weights.parent);model=YOLO(weights.name)
        if model.names!={int(k):v for k,v in mapping.items()}:raise ValueError('Damage mapping mismatch')
    for line in sys.stdin:
        try:
            request=json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                image=Image.open(request['image']).convert('RGB')
                result=model.predict(image,imgsz=config['imgsz'],conf=config['confidence'],iou=config['iou'],
                    max_det=config['max_det'],retina_masks=config['retina_masks'],device='cpu',verbose=False)[0]
            masks={};detections=[]
            if result.masks is not None:
                arrays=result.masks.data.cpu().numpy()>.5
                if tuple(arrays.shape[1:])!=(image.height,image.width):raise ValueError('Damage mask coordinate mismatch')
                unions={name:np.zeros((image.height,image.width),bool) for name in mapping.values()}
                for index,mask in enumerate(arrays):
                    name=mapping[str(int(result.boxes.cls[index]))];unions[name]|=mask
                    detections.append(dict(category=name,confidence=float(result.boxes.conf[index]),pixels=int(mask.sum())))
                for name,mask in unions.items():
                    if mask.any():
                        output=io.BytesIO();Image.fromarray(mask.astype('uint8')*255).save(output,format='PNG');masks[name]=base64.b64encode(output.getvalue()).decode()
            print(json.dumps(dict(width=image.width,height=image.height,masks=masks,detections=detections)),flush=True)
        except Exception as exc:print(json.dumps({'error':type(exc).__name__+': '+str(exc)}),flush=True)


if __name__=='__main__':main()
