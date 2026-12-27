"""Verify and extract the supplied frozen Model 03B; no model download or training."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('package',type=Path);args=parser.parse_args()
    with ZipFile(args.package) as archive:
        config=json.loads(archive.read('03_integration_config.json'))
        mapping=json.loads(archive.read('03_class_mapping.json'))
        choice=json.loads(archive.read('frozen_validation_choice.json'))
        weights=archive.read(config['weights'])
        digest=hashlib.sha256(weights).hexdigest()
        if digest!=config['weights_sha256'] or digest!=choice['weights_sha256']['s'] or config['classes']!=mapping:
            raise ValueError('Frozen Model 03B checksum or mapping mismatch')
        folder=ROOT/'config/model03';folder.mkdir(parents=True,exist_ok=True)
        for name in ('03_integration_config.json','03_class_mapping.json','frozen_validation_choice.json','test_model_card.json'):
            (folder/name).write_bytes(archive.read(name))
        (folder/'inference_config.json').write_text(json.dumps(config,indent=2)+'\n')
        target=ROOT/'models/model03'/config['weights'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(weights)
        print('Verified Model 03B SHA-256: '+digest)


if __name__=='__main__':main()
