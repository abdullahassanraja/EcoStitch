"""Actual local pose smoke visualization; not an accuracy or physical-size benchmark."""
import argparse
import io
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.services import landmarks, model01_client, model02_client, segmentation


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--image',type=Path,default=ROOT/'shirt.webp')
    parser.add_argument('--category',choices=list(landmarks.RAW_CLASSES))
    args=parser.parse_args()
    try:
        metadata,assets,_=segmentation.predict(args.image)
        category=args.category or metadata['category']
        if not category:raise ValueError('No automatic category; supply --category after reviewing the image')
        mask=np.asarray(Image.open(io.BytesIO(assets['mask'])).convert('L'))>127
        result=landmarks.predict(args.image,mask,category)
        result['evidence_note']='Actual inference on supplied photo; held-out status unknown; no ground truth accuracy or physical dimensions'
        output=ROOT/'artifacts/model02-smoke';output.mkdir(parents=True,exist_ok=True)
        image=segmentation.read_image(args.image.read_bytes());draw=ImageDraw.Draw(image)
        for index,point in enumerate(result['points']):
            x,y=point['x'],point['y'];draw.ellipse((x-4,y-4,x+4,y+4),fill='#ffd27c' if point['source']=='geometric' else '#ceff00',outline='black')
            draw.text((x+5,y),str(index+1),fill='red')
        image.save(output/'landmarks.png');(output/'prediction.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(dict(category=category,points=len(result['points']),
            model_points=sum(p['source']=='model02b' for p in result['points']),output=str(output))))
    finally:
        model01_client.client.close();model02_client.client.close()


if __name__=='__main__':
    main()
