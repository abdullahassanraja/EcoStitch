"""Persistent, offline frozen CLIP vision features and exported Logistic Regression."""
import argparse
import contextlib
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys


def digest(path):
    value=hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda:source.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


def load(weights,config_path,mapping_path):
    config=json.loads(config_path.read_text());mapping=json.loads(mapping_path.read_text());root=weights.parent
    manifest=json.loads((config_path.parent/'04_artifact_checksums.json').read_text())
    for name,expected in manifest.items():
        if digest(root/name)!=expected:raise ValueError('Fabric artifact checksum mismatch: '+name)
    if digest(weights)!=config['classifier_sha256'] or list(mapping.values())!=config['classes']:raise ValueError('Frozen fabric contract mismatch')
    for package,key in [('transformers','transformers_version'),('scikit-learn','scikit_learn_version')]:
        if importlib.metadata.version(package)!=config[key]:raise ValueError('Use the exact exported '+package+' version')
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';os.environ['TOKENIZERS_PARALLELISM']='false'
    import joblib
    import torch
    from transformers import CLIPModel,CLIPImageProcessor
    torch.set_num_threads(2)
    classifier=joblib.load(weights)
    if classifier.n_features_in_!=config['feature_dimension'] or classifier.classes_.tolist()!=[int(k) for k in mapping]:raise ValueError('Classifier feature/class contract mismatch')
    processor=CLIPImageProcessor.from_pretrained(root/config['clip_directory'],local_files_only=True)
    model=CLIPModel.from_pretrained(root/config['clip_directory'],local_files_only=True).eval().to('cpu')
    return config,mapping,manifest,processor,model,classifier


def main():
    parser=argparse.ArgumentParser()
    for name in ('weights','config','mapping'):parser.add_argument('--'+name,required=True,type=Path)
    args=parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        config,mapping,manifest,processor,model,classifier=load(args.weights,args.config,args.mapping)
        import numpy as np
        import torch
        from PIL import Image
    for line in sys.stdin:
        try:
            request=json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                image=Image.open(request['image']).convert('RGB')
                batch=processor(images=image,return_tensors='pt')
                with torch.inference_mode():
                    pooled=model.vision_model(pixel_values=batch['pixel_values']).pooler_output
                    features=torch.nn.functional.normalize(model.visual_projection(pooled),p=2,dim=-1).cpu().numpy().astype('float32')
                if features.shape!=(1,config['feature_dimension']) or not np.isfinite(features).all():raise ValueError('Invalid CLIP feature vector')
                probabilities=classifier.predict_proba(features)[0]
            output=dict(scores=[dict(fabric=mapping[str(int(label))],score=float(score)) for label,score in zip(classifier.classes_,probabilities)],
                feature_dimension=int(features.shape[1]),feature_l2_norm=float(np.linalg.norm(features[0])),feature_dtype=str(features.dtype),
                preprocessed_shape=list(batch['pixel_values'].shape),classifier_sha256=config['classifier_sha256'],
                clip_sha256=manifest['clip_model/pytorch_model.bin'],preprocessor_sha256=manifest['clip_model/preprocessor_config.json'])
            print(json.dumps(output),flush=True)
        except Exception as exc:print(json.dumps({'error':type(exc).__name__+': '+str(exc)}),flush=True)


if __name__=='__main__':main()
