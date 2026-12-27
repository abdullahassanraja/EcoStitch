"""Actual local top-three appearance smoke with persistent worker reuse; no accuracy claim."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.services import fabric,model04_client


def main():
    try:
        result=fabric.predict(ROOT/'shirt.webp')
        if not result['available']:raise RuntimeError(result['warning'])
        pid=model04_client.client.process.pid
        again=fabric.predict(ROOT/'shirt.webp')
        assert model04_client.client.process.pid==pid and result['scores']==again['scores']
        assert result['provenance']['preprocessed_shape']==[1,3,224,224]
        assert abs(result['provenance']['feature_l2_norm']-1)<1e-5
        result.update(worker_reused=True,source='Repository shirt.webp; held-out status and true fabric composition unknown; not an accuracy benchmark')
        out=ROOT/'artifacts/model04-smoke';out.mkdir(parents=True,exist_ok=True);(out/'prediction.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    finally:model04_client.client.close()


if __name__=='__main__':main()
