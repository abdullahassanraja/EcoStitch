"""Hosted Gradio orchestration only; no local weights or heavy ML dependencies."""
import json
import os
from pathlib import Path
import sys
import time


def emit(**value):print(json.dumps(value),flush=True)


def classify(error):
    text=str(error).lower()
    if 'quota' in text or 'exceeded' in text:return 'quota'
    if '401' in text or '403' in text or 'unauthorized' in text:return 'authentication'
    if 'timeout' in text or isinstance(error,TimeoutError):return 'timeout'
    if 'queue' in text and ('full' in text or 'limit' in text):return 'queue_full'
    return 'provider_unavailable'


def run(payload):
    from gradio_client import Client,handle_file
    config=payload['config'];job=None;client=None;previous=None
    try:
        client=Client(config['space'],token=os.getenv('ECOSTITCH_HF_TOKEN') or None,
            download_files=payload['output_dir'],max_workers=1,verbose=False,analytics_enabled=False,
            httpx_kwargs={'timeout':30})
        job=client.submit(person_image=handle_file(payload['person']),garment_image=handle_file(payload['product']),
            category=payload['category'],garment_photo_type=payload['photo_type'],
            num_timesteps=config['num_timesteps'],guidance_scale=config['guidance_scale'],seed=config['seed'],
            segmentation_free=config['segmentation_free'],api_name=config['api_name'])
        deadline=time.monotonic()+config['inference_timeout_seconds']
        while not job.done():
            if time.monotonic()>deadline:raise TimeoutError('Hosted job timed out')
            status=job.status().code.name
            stage='processing' if status in ('PROCESSING','ITERATING','GENERATING') else 'queued'
            if stage!=previous:emit(state=stage);previous=stage
            time.sleep(1)
        result=job.result()
        if not isinstance(result,str):emit(error='invalid_response');return
        target=Path(result).resolve();root=Path(payload['output_dir']).resolve()
        if root not in target.parents or not target.is_file() or target.stat().st_size>6_000_000:
            emit(error='invalid_response');return
        emit(result=str(target))
    except Exception as exc:
        emit(error=classify(exc))
        if job is not None:
            try:job.cancel()
            except Exception:pass
    finally:
        if client is not None:client.close()


if __name__=='__main__':run(json.loads(sys.stdin.readline()))
