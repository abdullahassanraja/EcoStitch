"""Stored-guide coverage, strict local output validation and owned persistence."""
import copy
import io
import json
import os
import tempfile
import threading
import unittest
from unittest.mock import patch
import httpx
import numpy as np
from PIL import Image
from app.services import stitching_guides as guides, stitching_llm as llm, local_store
from app.services.product_library import CATALOGUE
from auth_test_support import authenticated_client, confirm_garment_fixture


class GuideTests(unittest.TestCase):
    def setUp(self):
        self.product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        self.recipe=guides.recipe_for(self.product)
        self.tips=guides.tips_for(self.product['family'],'denim')
        self.choice=guides.stored_choice(self.recipe,self.tips)

    def test_all_active_sizes_preserve_locked_facts_and_complete_steps(self):
        self.assertEqual(len(CATALOGUE),13)
        self.assertEqual(len({p['family'] for p in CATALOGUE}),11)
        for product in CATALOGUE:
            with self.subTest(product=product['id']):
                recipe=guides.recipe_for(product);tips=guides.tips_for(product['family'],'unknown')
                placements=[dict(piece_id=f'{i}:{q}',x_cm=0,y_cm=0,width_cm=p['width_cm'],height_cm=p['height_cm'],rotated=False)
                            for i,p in enumerate(product['pieces'],1) for q in range(1,p['quantity']+1)]
                facts=guides.facts(dict(garment_type='t_shirt'),dict(layout=[dict(id='stock',placements=placements)],measurement_basis='estimated'),product)
                rendered=guides.render(facts,recipe,tips,guides.stored_choice(recipe,tips),'Approximate')
                self.assertEqual(rendered['locked_project'],facts)
                self.assertEqual(len(rendered['steps']),len(recipe['steps']))
                self.assertEqual({p for s in recipe['steps'] for p in s['panels']},{p['id'] for p in facts['panels']})
                self.assertTrue(rendered['materials']);self.assertTrue(rendered['tools'])
                self.assertFalse(rendered['physical_sewing_validated'])
                alternate=guides.stored_choice(recipe,tips)
                for step in alternate['steps']:step['variant']='standard'
                self.assertEqual(guides.render(facts,recipe,tips,alternate,'Approximate')['locked_project'],facts)
                self.recipe,self.tips,self.choice=recipe,tips,guides.stored_choice(recipe,tips)
                result,metrics,_=self.call_model(facts=facts)
                self.assertEqual(result,self.choice,metrics)

    def test_unreviewed_text_dimensions_order_and_tips_rejected(self):
        mutations=[lambda c:c.update(measurements=[999]),lambda c:c['steps'].reverse(),
                   lambda c:c['steps'][0].update(instruction='Cut extra fabric'),
                   lambda c:c['steps'][0].update(variant='invented'),lambda c:c.update(tip_ids=[]),
                   lambda c:c.update(tip_ids=['care','unreviewed']),lambda c:c['steps'][0].update(variant=[])]
        for mutate in mutations:
            value=copy.deepcopy(self.choice);mutate(value)
            with self.assertRaises(ValueError):guides.validate_choice(value,self.recipe,self.tips)

    def call_model(self,mode='valid',memory=4000,facts=None):
        calls=[]
        def handler(request):
            calls.append(request)
            if request.url.path=='/api/tags':return httpx.Response(200,json={'models':[{'name':llm.CONFIG['model']}]})
            if request.url.path=='/api/generate':return httpx.Response(200,json={'done':True})
            if mode=='timeout':raise httpx.ReadTimeout('test timeout',request=request)
            return httpx.Response(200,json=dict(done=True,eval_count=40,message=dict(content=json.dumps(self.choice) if mode=='valid' else 'invalid')))
        client=httpx.Client(transport=httpx.MockTransport(handler),base_url=llm.CONFIG['base_url'])
        with patch.object(llm.httpx,'Client',return_value=client),patch.object(llm.runtime_memory,'snapshot',return_value=dict(available_mb=memory)),patch.object(llm.inference_budget,'release_idle_workers'):
            result,metrics=llm.generate(facts or {},self.recipe,self.tips)
        return result,metrics,calls

    def test_bounded_request_and_explicit_unload(self):
        result,metrics,calls=self.call_model()
        self.assertEqual(result,self.choice);self.assertTrue(metrics['actual_llm_inference'])
        payload=json.loads(next(c.content for c in calls if c.url.path=='/api/chat'))
        self.assertIs(payload['think'],False);self.assertEqual(payload['keep_alive'],0)
        self.assertEqual(payload['options']['num_ctx'],2048);self.assertEqual(payload['options']['num_gpu'],0)
        self.assertEqual(calls[-1].url.path,'/api/generate');self.assertTrue(metrics['unload_requested'])

    def test_invalid_json_and_timeout_unload_and_fallback(self):
        for mode,reason in [('invalid','invalid_or_failed_response'),('timeout','timeout')]:
            result,metrics,calls=self.call_model(mode)
            self.assertIsNone(result);self.assertEqual(metrics['reason'],reason)
            self.assertEqual(calls[-1].url.path,'/api/generate')
            if mode=='invalid':self.assertTrue(metrics['actual_llm_inference'])

    def test_low_memory_does_not_load_model(self):
        result,metrics,calls=self.call_model(memory=500)
        self.assertIsNone(result);self.assertEqual(metrics['reason'],'insufficient_available_memory')
        self.assertEqual(len(calls),1)

    def test_unavailable_runtime_falls_back(self):
        with patch.object(llm.httpx,'Client',side_effect=httpx.ConnectError('offline')):
            result,metrics=llm.generate({},self.recipe,self.tips)
        self.assertIsNone(result);self.assertEqual(metrics['reason'],'invalid_or_failed_response')

    def test_heavy_lock_blocks_other_inference_and_closes_idle_workers(self):
        from app.services import inference_budget as budget
        entered=threading.Event();finished=threading.Event()
        @budget.serialized
        def worker():entered.set()
        with budget.HEAVY_LOCK:
            thread=threading.Thread(target=lambda:(worker(),finished.set()));thread.start()
            self.assertFalse(entered.wait(.05))
        self.assertTrue(finished.wait(2));thread.join()
        class Idle:
            closed=False
            def close(self):self.closed=True
        idle=Idle()
        with patch.object(budget,'WORKERS',[idle]),budget.HEAVY_LOCK:budget.release_idle_workers()
        self.assertTrue(idle.closed)


class StitchingAPITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
        self.client=authenticated_client();yy,xx=np.indices((400,300))
        rgb=np.stack([40+(xx//8%2)*80,70+(yy//8%2)*70,np.full_like(xx,140)],axis=-1).astype('uint8')
        buffer=io.BytesIO();Image.fromarray(rgb).save(buffer,format='PNG')
        garment=local_store.create_garment(buffer.getvalue(),'t_shirt','M');self.id=garment['id']
        confirm_garment_fixture(self.client,garment)
        selected=self.client.post(f'/local/garments/{self.id}/selection',json={'product_id':'small_pouch'})
        self.assertEqual(selected.status_code,200,selected.text)
        self.base=f'/garments/{self.id}/stitching-guide'
        cut=f'/garments/{self.id}/cutting-review'
        self.assertEqual(self.client.get(self.base).status_code,409)
        preview=self.client.post(cut,json={}).json()['preview']
        result=self.client.post(cut+'/confirm',json={'preview_id':preview['id'],'review_acknowledged':True})
        self.assertEqual(result.status_code,200,result.text)

    def tearDown(self):self.client.close();self.env.stop();self.temp.cleanup()

    def test_stored_cache_ownership_and_invalidation(self):
        with patch.object(llm,'generate') as infer:
            name_url=f'/local/garments/{self.id}/name'
            self.assertEqual(self.client.put(name_url,json={'name':'  Weekend wallet  '}).json(),
                             {'project_name':'Weekend wallet'})
            self.assertEqual(self.client.get(f'/local/garments/{self.id}').json()['project_name'],'Weekend wallet')
            self.assertEqual(self.client.put(name_url,json={'name':'   '}).status_code,422)
            stored=self.client.get(self.base+'/stored')
            self.assertEqual(stored.status_code,200,stored.text)
            self.assertTrue(stored.json()['steps'])
            self.assertTrue(self.client.get(self.base).json()['requires_request'])
            value=self.client.post(self.base,json={});self.assertEqual(value.status_code,200,value.text)
            self.assertEqual(value.json()['guide']['method'],'stored')
            self.assertTrue(self.client.post(self.base,json={}).json()['cached'])
            self.assertEqual(self.client.get(self.base).json()['guide']['id'],value.json()['guide']['id'])
            infer.assert_not_called()
        with patch('app.services.auth_service.session_user',return_value={'id':'other','profile_complete':True}):
            self.assertEqual(self.client.put(name_url,json={'name':'Other'}).status_code,404)
            self.assertEqual(self.client.get(self.base+'/stored').status_code,404)
            self.assertEqual(self.client.get(self.base).status_code,404)
            self.assertEqual(self.client.post(self.base,json={}).status_code,404)
        local_store.update_garment_status(self.id,{'cutting_confirmed_id':None})
        self.assertEqual(self.client.get(self.base+'/stored').status_code,409)
        self.assertEqual(self.client.get(self.base).status_code,409)

    def test_personalization_validation_cache_and_fallback(self):
        from app.services import stitching_store
        _,_,recipe,_,tips,_=stitching_store.context(self.id)
        choice=guides.stored_choice(recipe,tips)
        with patch.object(llm,'generate',return_value=(choice,dict(reason=None))) as infer:
            value=self.client.post(self.base,json={'personalize':True}).json()
            self.assertEqual(value['guide']['method'],'qwen3_reviewed_selection')
            self.assertTrue(self.client.post(self.base,json={'personalize':True}).json()['cached'])
            self.assertEqual(infer.call_count,1)
        with patch.dict(llm.CONFIG,version=999),patch.object(llm,'generate',return_value=({'measurements':[999]},dict(reason=None))):
            value=self.client.post(self.base,json={'personalize':True}).json()['guide']
            self.assertEqual(value['method'],'stored_fallback');self.assertEqual(value['fallback_reason'],'invalid_guide_selection')
        with patch.dict(llm.CONFIG,version=998),patch.object(llm,'generate',return_value=(None,dict(reason='timeout'))):
            value=self.client.post(self.base,json={'personalize':True}).json()['guide']
            self.assertEqual(value['method'],'stored_fallback');self.assertEqual(value['fallback_reason'],'timeout')

    def test_source_revision_during_generation_rejected(self):
        def changed(*args):
            local_store.update_garment_status(self.id,{'cutting_confirmed_id':None})
            return None,dict(reason='timeout')
        with patch.object(llm,'generate',side_effect=changed):
            self.assertEqual(self.client.post(self.base,json={'personalize':True}).status_code,409)
