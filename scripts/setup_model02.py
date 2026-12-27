"""Extract and verify the frozen user-provided Model 02B package only."""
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
        card = json.loads(archive.read('test_model_card.json'))
        schema = json.loads(archive.read('pose_schema.json'))
        weights = archive.read('02_essential_landmarks.pt')
        digest = hashlib.sha256(weights).hexdigest()
        if digest != card['weights_sha256'] or schema != card['schema'] or schema['kpt_shape'] != [16, 3]:
            raise ValueError('Frozen Model 02B checksum/schema mismatch')
        config = ROOT / 'config/model02'
        config.mkdir(parents=True, exist_ok=True)
        for name in ('pose_schema.json', 'train_median_templates.json', 'test_model_card.json'):
            (config / name).write_bytes(archive.read(name))
        settings = dict(weights_sha256=digest, image_size=card['settings']['imgsz'],
            confidence_threshold=card['comparison_thresholds']['box_conf'],
            point_confidence=card['comparison_thresholds']['point_conf'])
        (config / 'inference_config.json').write_text(json.dumps(settings, indent=2)+'\n')
        target = ROOT / 'models/model02/02_essential_landmarks.pt'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(weights)
        print('Verified Model 02B SHA-256: '+digest)


if __name__ == '__main__':
    main()
