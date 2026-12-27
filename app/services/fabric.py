"""Appearance scores require human confirmation; they do not prove fiber composition."""
import json
import math
from pathlib import Path
from app.services import model04_client

CONFIG=json.loads((Path(__file__).resolve().parents[2]/'config/model04/inference_config.json').read_text())
CLASSES=tuple(CONFIG['classes'])


def predict(path):
    try:
        output=model04_client.client.predict(path)
        scores=output['scores']
        if len(scores)!=len(CLASSES) or {v['fabric'] for v in scores}!=set(CLASSES):raise ValueError('Classifier mapping mismatch')
        if any(not math.isfinite(v['score']) or not 0<=v['score']<=1 for v in scores):raise ValueError('Invalid classifier scores')
        if abs(sum(v['score'] for v in scores)-1)>1e-3:raise ValueError('Invalid classifier score sum')
        scores=sorted(scores,key=lambda v:v['score'],reverse=True)
        return dict(available=True,scores=scores,top_three=scores[:CONFIG['top_k']],
            review_suggested=scores[0]['score']<CONFIG['review_threshold'],
            provenance={k:v for k,v in output.items() if k!='scores'},requires_confirmation=True,
            warning='Appearance estimate only. Classifier scores do not establish fabric composition.')
    except Exception:
        return dict(available=False,scores=[],top_three=[],review_suggested=True,requires_confirmation=True,
            warning='AI fabric estimate unavailable. Choose a supported fabric manually or mark uncertain / unknown.')
