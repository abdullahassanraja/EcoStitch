"""Hosted job orchestration tests use explicit doubles, never pretend model output."""
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from threading import Event
from unittest.mock import patch
from PIL import Image
import test_try_on as baseline
from app.services import local_store,try_on,try_on_jobs as jobs
from scripts import try_on_worker


class HostedTryOnTests(unittest.TestCase):
    def setUp(self):
        baseline.TryOnTests.setUp(self)
        self.submit=patch.object(jobs.POOL,'submit');self.scheduled=self.submit.start()
        self.provider=patch.object(jobs,'available',return_value=True);self.provider.start()
        response=self.a.post('/try-on/inputs',json=self.payload);self.input=response.json()['id']

    def tearDown(self):
        self.provider.stop();self.submit.stop();baseline.TryOnTests.tearDown(self)

    def create(self,client=None,**changes):
        return (client or self.a).post('/try-on/jobs',json=dict(input_id=self.input,remote_processing_consent=True,**changes))

    def doc(self,identifier):
        with local_store.connection() as db:return json.loads(db.execute('SELECT document FROM try_on_jobs WHERE id=?',(identifier,)).fetchone()['document'])

    def execute(self,identifier,error=None,outside=False):
        doc=self.doc(identifier);folder=jobs.directory(doc['owner_id'],doc['input_id'],identifier)
        target=folder/('outside.jpg' if outside else 'provider/image.webp');target.parent.mkdir(parents=True,exist_ok=True)
        Image.new('RGB',(64,96),'navy').save(target)
        value={'error':error} if error else {'result':str(target)}
        fake=SimpleNamespace(stdin=io.StringIO(),stdout=iter([json.dumps({'state':'processing'})+'\n',json.dumps(value)+'\n']),
                             wait=lambda **kw:0,poll=lambda:0,kill=lambda:None)
        with patch.object(jobs.subprocess,'Popen',return_value=fake):jobs.run(doc,['person.jpg','product.jpg'])

    def test_consent_input_validation_and_missing_client(self):
        self.assertEqual(self.a.post('/try-on/jobs',json={'input_id':self.input,'remote_processing_consent':False}).status_code,409)
        self.assertEqual(self.a.post('/try-on/jobs',json={'input_id':self.input,'remote_processing_consent':'true'}).status_code,422)
        self.assertEqual(self.a.post('/try-on/jobs',json={'input_id':self.input}).status_code,422)
        self.assertEqual(self.create(photo_type='unsupported').status_code,422)
        with patch.object(jobs,'available',return_value=False):self.assertEqual(self.create().status_code,409)
        self.scheduled.assert_not_called()
        row=self.a.post('/try-on/inputs',json={**self.payload,'category':'tote'}).json()
        self.assertEqual(self.a.post('/try-on/jobs',json=dict(input_id=row['id'],remote_processing_consent=True)).status_code,409)

    def test_owner_queue_and_no_inference_on_reads(self):
        self.assertEqual(len(self.a.get('/try-on/inputs').json()),1)
        self.assertEqual(self.b.get('/try-on/inputs').json(),[])
        self.assertEqual(self.create(client=self.b).status_code,404)
        response=self.create();self.assertEqual(response.status_code,202,response.text);value=response.json()
        self.assertEqual(value['status'],'queued');self.assertIsNone(value['result_url'])
        self.assertNotIn('owner_id',value);self.assertNotIn('epoch',value)
        self.assertEqual(self.create().status_code,409)
        for suffix in ('','/image','/save'):
            response=self.b.post('/try-on/jobs/'+value['id']+suffix,json={}) if suffix=='/save' else self.b.get('/try-on/jobs/'+value['id']+suffix)
            self.assertEqual(response.status_code,404)
        self.assertEqual(self.b.get('/try-on/jobs').json(),[])
        self.assertEqual(self.a.delete('/try-on/inputs/'+self.input).status_code,409)
        for _ in range(2):self.assertEqual(self.a.get('/try-on/jobs/'+value['id']).json()['status'],'queued')
        self.assertEqual(self.scheduled.call_count,1)

    def test_valid_result_persistence_save_download_and_deletion(self):
        value=self.create().json();self.execute(value['id'])
        job=self.a.get('/try-on/jobs/'+value['id']).json();self.assertEqual(job['status'],'completed')
        name_url='/try-on/jobs/'+job['id']+'/name'
        self.assertEqual(self.b.put(name_url,json={'name':'Other'}).status_code,404)
        self.assertEqual(self.a.put(name_url,json={'name':'  Pink hoodie  '}).json()['project_name'],'Pink hoodie')
        image=self.a.get(job['result_url']);self.assertEqual(image.status_code,200);self.assertTrue(image.content.startswith(b'\xff\xd8'))
        self.assertIn('attachment',self.a.get(job['result_url']+'?download=true').headers['content-disposition'])
        self.assertTrue(self.a.post('/try-on/jobs/'+job['id']+'/save').json()['saved'])
        with patch.object(jobs,'EPOCH','new-process'):
            self.assertTrue(self.a.get('/try-on/jobs/'+job['id']).json()['saved'])
            self.assertEqual(self.a.get('/try-on/jobs/'+job['id']).json()['project_name'],'Pink hoodie')
        path=jobs.directory('a',self.input,job['id'])/'result.jpg';self.assertTrue(path.exists())
        self.assertEqual(self.a.delete('/try-on/inputs/'+self.input).status_code,200)
        self.assertFalse(path.exists());self.assertEqual(self.a.get(job['result_url']).status_code,404)

    def test_quota_timeout_unavailable_and_invalid_output(self):
        for code in ('quota','timeout','provider_unavailable','invalid_response'):
            value=self.create().json();self.execute(value['id'],error=code)
            job=self.a.get('/try-on/jobs/'+value['id']).json()
            self.assertEqual(job['status'],'failed');self.assertEqual(job['error_code'],code);self.assertIsNone(job['result_url'])
            self.assertEqual(self.a.get('/try-on/jobs/'+value['id']+'/image').status_code,409)
        self.assertEqual(self.scheduled.call_count,4)

    def test_output_path_escape_and_missing_inputs(self):
        value=self.create().json();self.execute(value['id'],outside=True)
        self.assertEqual(self.a.get('/try-on/jobs/'+value['id']).json()['error_code'],'invalid_response')
        with local_store.connection() as db:paths=json.loads(db.execute('SELECT paths FROM try_on_inputs WHERE id=?',(self.input,)).fetchone()['paths'])
        try_on.private_path(paths[0]).unlink()
        self.assertEqual(self.create().status_code,409)

    def test_global_queue_limit_and_restart_failure(self):
        value=self.create().json()
        other=self.b.post('/try-on/inputs',json=self.payload).json()
        with patch.dict(jobs.CONFIG,maximum_pending=1):
            response=self.b.post('/try-on/jobs',json=dict(input_id=other['id'],remote_processing_consent=True))
            self.assertEqual(response.status_code,409)
        with patch.object(jobs,'EPOCH','restarted'):
            self.assertEqual(self.a.get('/try-on/jobs/'+value['id']).json()['error_code'],'restarted')
        self.assertEqual(self.create().status_code,202)

    def test_project_ownership(self):
        import base64
        response=self.b.post('/local/garments',json=dict(image_data=self.payload['product_image'],garment_type='t_shirt',size_label='M'))
        self.assertEqual(response.status_code,201,response.text)
        self.assertEqual(self.create(project_id=response.json()['id']).status_code,404)
        self.scheduled.assert_not_called()
        own=self.a.post('/local/garments',json=dict(image_data=self.payload['product_image'],garment_type='t_shirt',size_label='M')).json()
        before=self.a.get('/local/garments/'+own['id']).json()
        self.assertEqual(self.create(project_id=own['id']).status_code,202)
        self.assertEqual(self.a.get('/local/garments/'+own['id']).json(),before)

    def test_parent_deadline_kills_a_stalled_worker(self):
        value=self.create().json();doc=self.doc(value['id']);killed=Event()
        def lines():
            killed.wait(1)
            return
            yield ''
        fake=SimpleNamespace(stdin=io.StringIO(),stdout=lines(),kill=killed.set,wait=lambda **kw:0,poll=lambda:0)
        with patch.dict(jobs.CONFIG,worker_timeout_seconds=.03),patch.object(jobs.subprocess,'Popen',return_value=fake):jobs.run(doc,['p','g'])
        self.assertTrue(killed.is_set())
        self.assertEqual(self.a.get('/try-on/jobs/'+value['id']).json()['error_code'],'timeout')


class HostedWorkerTests(unittest.TestCase):
    def test_error_classification(self):
        for text,expected in [('GPU quota exceeded','quota'),('401 Unauthorized','authentication'),('queue full','queue_full'),('read timeout','timeout'),('down','provider_unavailable')]:
            self.assertEqual(try_on_worker.classify(RuntimeError(text)),expected)

    def test_worker_timeout_cancels_job_and_keeps_error_safe(self):
        job=SimpleNamespace(done=lambda:False,cancel=lambda:True)
        client=SimpleNamespace(submit=lambda **kw:job,close=lambda:None)
        package=SimpleNamespace(Client=lambda *a,**kw:client,handle_file=lambda p:p)
        payload=dict(config=jobs.CONFIG,person='p.jpg',product='g.jpg',category='tops',photo_type='flat-lay',output_dir='unused')
        with patch.dict('sys.modules',gradio_client=package),patch.object(try_on_worker.time,'monotonic',side_effect=[0,181]),patch.object(try_on_worker,'emit') as emit:
            try_on_worker.run(payload)
        emit.assert_called_once_with(error='timeout')
