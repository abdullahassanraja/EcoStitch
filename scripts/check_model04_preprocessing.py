"""Run in the inference environment; checks frozen pixels, not classification accuracy."""
import json
import os
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]


def main():
    os.environ['HF_HUB_OFFLINE']='1'
    from transformers import CLIPImageProcessor
    folder=ROOT/'models/model04/clip_model';config=json.loads((folder/'preprocessor_config.json').read_text())
    assert config['size']==224 and config['crop_size']==224 and config['resample']==3
    assert all(config[k] for k in ('do_resize','do_center_crop','do_normalize'))
    processor=CLIPImageProcessor.from_pretrained(folder,local_files_only=True)
    red=Image.new('RGBA',(64,32),(255,0,0,80)).convert('RGB')
    pixels=processor(images=red,return_tensors='np')['pixel_values']
    assert pixels.shape==(1,3,224,224)
    expected=(np.array([1.,0.,0.])-config['image_mean'])/config['image_std']
    np.testing.assert_allclose(pixels[0,:,100,100],expected,atol=1e-5)
    stripe=np.zeros((224,448,3),'uint8');stripe[:,:112]=[255,0,0];stripe[:,112:336]=[0,255,0];stripe[:,336:]=[0,0,255]
    crop=processor(images=Image.fromarray(stripe),return_tensors='np')['pixel_values']
    green=(np.array([0.,1.,0.])-config['image_mean'])/config['image_std']
    np.testing.assert_allclose(crop[0,:,100,100],green,atol=1e-5)
    report=dict(rgb_normalization_verified=True,center_crop_verified=True,resize_shape=list(pixels.shape),resample='exported PIL bicubic (3)',physical_composition_claim=False)
    out=ROOT/'docs/runtime/model04-preprocessing.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps(report))


if __name__=='__main__':main()
