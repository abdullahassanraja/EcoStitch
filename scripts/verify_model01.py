"""Real local inference smoke check, not an accuracy benchmark."""
import base64
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image
import numpy as np
from app.services import model01_client, segmentation


def main():
    path = ROOT / 'shirt.webp'
    first = model01_client.client.predict(path)
    process_id = model01_client.client.process.pid
    second = model01_client.client.predict(path, 'yolo_largest')
    assert model01_client.client.process.pid == process_id
    image = segmentation.read_image(path.read_bytes())
    mask = segmentation.decode_mask(first['mask_png'], image.size)
    assert (first['width'], first['height']) == image.size
    assert mask.any() and first['category'] in model01_client.classes().values()
    output = ROOT / 'artifacts/model01-smoke'
    output.mkdir(parents=True, exist_ok=True)
    for name, raw in segmentation.images(image, mask).items():
        (output / (name + '.png')).write_bytes(raw)
    report = {key: value for key, value in first.items() if key != 'mask_png'}
    report.update(worker_reused=True, mask_pixels=int(mask.sum()),
                  source='Existing repository shirt.webp; held-out status unknown; no ground truth scores')
    (output / 'inference.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    model01_client.client.close()


if __name__ == '__main__':
    main()
