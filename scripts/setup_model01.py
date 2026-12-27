"""Verify and copy the user-provided Model 01 package; never download weights."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('package', type=Path)
    args = parser.parse_args()
    with ZipFile(args.package) as archive:
        config = json.loads(archive.read('inference_config.json'))
        mapping = json.loads(archive.read('class_mapping.json'))
        card = json.loads(archive.read('test_model_card.json'))
        weights = archive.read('01_garment_segmentation.pt')
    digest = hashlib.sha256(weights).hexdigest()
    if digest != config['weights_sha256'] or digest != card['weights_sha256']:
        raise ValueError('Model 01 checksum mismatch')
    target = ROOT / 'models/model01/01_garment_segmentation.pt'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(weights)
    frozen = ROOT / 'config/model01'
    frozen.mkdir(parents=True, exist_ok=True)
    for name, value in [('inference_config.json', config), ('class_mapping.json', mapping),
                        ('test_model_card.json', card)]:
        (frozen / name).write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps({'weights': str(target), 'sha256': digest, 'classes': mapping['shape_names']}))


if __name__ == '__main__':
    main()
