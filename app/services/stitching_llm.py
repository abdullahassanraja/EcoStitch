"""Bounded local-only Qwen3 selection of reviewed wording; no free-form sewing facts."""
import json
from pathlib import Path
from time import perf_counter
import httpx
from app.services import inference_budget,runtime_memory

CONFIG=json.loads((Path(__file__).resolve().parents[2]/'config/stitching_llm.json').read_text(encoding='utf-8'))
SETUP=f"Install Ollama from https://ollama.com/download/windows, start the local server, then run ollama pull qwen3:1.7b. Personalization requires at least {CONFIG['minimum_available_mb']} MB available RAM. See docs/STITCHING_SETUP.md for the E: launcher. Stored guides work without Ollama."


class Unavailable(ValueError):pass


def response_schema(step_ids,tip_ids):
    return dict(type='object',additionalProperties=False,required=['steps','tip_ids'],properties={
        'steps':dict(type='array',minItems=len(step_ids),maxItems=len(step_ids),items=dict(type='object',additionalProperties=False,
            required=['id','variant'],properties={'id':dict(type='string',enum=step_ids),'variant':dict(type='string',enum=['standard','beginner'])})),
        'tip_ids':dict(type='array',uniqueItems=True,minItems=len(tip_ids),maxItems=len(tip_ids),items=dict(type='string',enum=tip_ids))})


def generate(facts,recipe,allowed_tips):
    start=perf_counter();metrics=dict(model=CONFIG['model'],actual_llm_inference=False,memory_before=runtime_memory.snapshot())
    prompt=json.dumps(dict(project=facts,steps=[dict(id=s['id'],panels=s['panels'],variants=s['variants']) for s in recipe['steps']],
        tips=allowed_tips),separators=(',',':'))
    schema=response_schema([s['id'] for s in recipe['steps']],list(allowed_tips))
    if len(prompt)>CONFIG['maximum_prompt_characters']:
        return None,dict(**metrics,reason='prompt_budget_exceeded',latency_ms=round((perf_counter()-start)*1000,2))
    acquired=False;requested=False
    try:
        with httpx.Client(base_url=CONFIG['base_url'],trust_env=False) as client:
            try:
                response=client.get('/api/tags',timeout=2);response.raise_for_status()
            except httpx.HTTPError as exc:raise Unavailable('ollama_unavailable') from exc
            if CONFIG['model'] not in {m.get('name') for m in response.json().get('models',[])}:raise Unavailable('model_missing')
            acquired=inference_budget.HEAVY_LOCK.acquire(blocking=False)
            if not acquired:raise Unavailable('heavy_inference_busy')
            inference_budget.release_idle_workers()
            memory=runtime_memory.snapshot();metrics['memory_before_model']=memory
            if memory['available_mb'] is None or memory['available_mb']<CONFIG['minimum_available_mb']:
                raise Unavailable('insufficient_available_memory')
            payload=dict(model=CONFIG['model'],think=False,stream=False,keep_alive=0,format=schema,
                options=dict(num_ctx=CONFIG['num_ctx'],num_predict=CONFIG['num_predict'],num_thread=CONFIG['num_thread'],num_gpu=0,temperature=0),
                messages=[dict(role='system',content='Return JSON only. Select reviewed wording variants. Keep every step ID in the supplied order and include every supplied tip ID. No new text, measurements, panels, materials or instructions. /no_think'),
                          dict(role='user',content=prompt)])
            try:
                requested=True;metrics['llm_request_sent']=True
                response=client.post('/api/chat',json=payload,timeout=CONFIG['timeout_seconds']);response.raise_for_status()
                data=response.json()
                metrics['actual_llm_inference']=bool(data.get('eval_count',0)>0)
                if data.get('done') is not True or data.get('done_reason')=='length':raise ValueError('incomplete_response')
                if data.get('message',{}).get('thinking'):raise ValueError('unexpected_thinking_output')
                result=json.loads(data['message']['content'])
                metrics.update({key:data.get(key) for key in ('total_duration','load_duration','eval_count','eval_duration','prompt_eval_count')})
                metrics.update(reason=None,latency_ms=round((perf_counter()-start)*1000,2))
                return result,metrics
            finally:
                if requested:
                    try:
                        unload=client.post('/api/generate',json=dict(model=CONFIG['model'],keep_alive=0),timeout=3)
                        metrics['unload_requested']=unload.is_success
                    except httpx.HTTPError:metrics['unload_requested']=False
    except Unavailable as exc:metrics['reason']=str(exc)
    except httpx.TimeoutException:metrics['reason']='timeout'
    except (httpx.HTTPError,ValueError,KeyError,TypeError,OSError,RuntimeError):metrics['reason']='invalid_or_failed_response'
    finally:
        if acquired:inference_budget.HEAVY_LOCK.release()
        metrics['memory_after']=runtime_memory.snapshot()
        metrics['latency_ms']=round((perf_counter()-start)*1000,2)
    metrics['latency_ms']=round((perf_counter()-start)*1000,2)
    return None,metrics
