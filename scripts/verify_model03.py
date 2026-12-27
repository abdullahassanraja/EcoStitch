"""Actual local damage smoke; predictions are suspicions, not verified defects."""
import io
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.services import damage,model01_client,model03_client,segmentation


def main():
    try:
        path=ROOT/'shirt.webp';_,assets,_=segmentation.predict(path)
        mask=np.asarray(Image.open(io.BytesIO(assets['mask'])).convert('L'))>127
        metadata,masks,raw=damage.predict(path,mask)
        output=ROOT/'artifacts/model03-smoke';output.mkdir(parents=True,exist_ok=True)
        for name,content in damage.asset_bytes(segmentation.read_image(path.read_bytes()),masks,raw).items():(output/(name+'.png')).write_bytes(content)
        metadata.update(source='Repository shirt.webp; held-out status and true damage unknown',clipped_damage_pixels=int(damage.union(masks,mask.shape).sum()))
        (output/'prediction.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(metadata,indent=2))
    finally:model01_client.client.close();model03_client.client.close()


if __name__=='__main__':main()
