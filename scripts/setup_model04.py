"""Stream-verify all supplied fabric artifacts; never download or retrain weights."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('package',type=Path);args=parser.parse_args()
    target=ROOT/'models/model04';config_dir=ROOT/'config/model04';target.mkdir(parents=True,exist_ok=True);config_dir.mkdir(parents=True,exist_ok=True)
    with ZipFile(args.package) as archive:
        config=json.loads(archive.read('04_integration_config.json'));mapping=json.loads(archive.read('04_class_mapping.json'));manifest=json.loads(archive.read('04_artifact_checksums.json'))
        if config['classes']!=list(mapping.values()) or manifest[config['classifier']]!=config['classifier_sha256']:raise ValueError('Fabric mapping/checksum contract mismatch')
        for name,expected in manifest.items():
            parts=PurePosixPath(name)
            if parts.is_absolute() or '..' in parts.parts or '\\' in name:raise ValueError('Unsafe package member')
            path=target/name;path.parent.mkdir(parents=True,exist_ok=True);temporary=path.with_suffix(path.suffix+'.part');digest=hashlib.sha256()
            with archive.open(name) as source,temporary.open('wb') as output:
                for block in iter(lambda:source.read(1024*1024),b''):digest.update(block);output.write(block)
            if digest.hexdigest()!=expected:raise ValueError('Fabric artifact checksum mismatch: '+name)
            temporary.replace(path)
        for name in ('04_integration_config.json','04_class_mapping.json','04_artifact_checksums.json','frozen_validation_selection.json','test_model_card.json'):
            (config_dir/name).write_bytes(archive.read(name))
        runtime={**config,'weights_sha256':config['classifier_sha256']}
        (config_dir/'inference_config.json').write_text(json.dumps(runtime,indent=2)+'\n')
        print('Verified '+str(len(manifest))+' frozen fabric artifacts; all components remain local')


if __name__=='__main__':main()
