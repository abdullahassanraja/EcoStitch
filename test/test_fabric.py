"""Fabric review contracts; synthetic classifier scores do not claim model accuracy."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from auth_test_support import authenticated_client,uploaded_confirmed_fixture
from app.services import fabric,fabric_store,local_store


def output():
    return dict(scores=[dict(fabric=name,score=score) for name,score in zip(fabric.CLASSES,[.4,.3,.1,.08,.06,.04,.02])],
        feature_dimension=512,feature_l2_norm=1.,feature_dtype='float32')


class FabricTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='eco-fabric-');self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'SMTP_HOST':''});self.env.start()
        self.client=authenticated_client();self.garment=uploaded_confirmed_fixture(self.client,'jeans',include_fabric=False);self.gid=self.garment['id'];self.url=f'/garments/{self.gid}/fabric'
        self.model=patch('app.services.model04_client.client.predict',return_value=output());self.mock=self.model.start()

    def tearDown(self):self.model.stop();self.client.close();self.env.stop();self.temp.cleanup()

    def prediction(self):
        r=self.client.post(self.url+'/predict',json={});self.assertEqual(r.status_code,200,r.text);return r.json()

    def payload(self,state,selection='cotton'):
        return dict(prediction_id=state['prediction']['id'],selection=selection,review_acknowledged=True,
            expected_confirmation_id=(state.get('confirmed') or {}).get('id'))

    def test_frozen_mapping_configuration_and_provenance(self):
        self.assertEqual(fabric.CONFIG['feature_extraction'],'vision_model.pooler_output -> visual_projection -> L2 normalization')
        self.assertEqual(fabric.CONFIG['transformers_version'],'4.57.1');self.assertEqual(fabric.CONFIG['scikit_learn_version'],'1.6.1')
        self.assertEqual(fabric.CLASSES,('cotton','cotton_mixed','denim','polyester','silk','viscose','wool'))
        r=self.prediction()['prediction'];self.assertEqual(r['provenance']['feature_dimension'],512)

    def test_three_ranked_scores_and_confirmation_required(self):
        scores=output()['scores'];self.mock.return_value={**output(),'scores':list(reversed(scores))}
        state=self.prediction();top=state['prediction']['top_three'];self.assertEqual([v['fabric'] for v in top],['cotton','cotton_mixed','denim'])
        self.assertEqual(len(top),3);self.assertTrue(state['requires_confirmation']);self.assertEqual(self.client.post(f'/garments/{self.gid}/generate-panels').status_code,409)

    def test_high_score_still_requires_human_confirmation(self):
        r=output();r['scores']=[dict(fabric=n,score=.94 if i==0 else .01) for i,n in enumerate(fabric.CLASSES)];self.mock.return_value=r
        s=self.prediction();self.assertFalse(s['prediction']['review_suggested']);self.assertTrue(s['requires_confirmation'])

    def test_manual_correction_preserves_original_prediction(self):
        state=self.prediction();original=state['prediction'];r=self.client.post(self.url+'/confirm',json=self.payload(state,'denim'));self.assertEqual(r.status_code,200,r.text)
        self.assertTrue(r.json()['confirmed']['corrected']);self.assertEqual(r.json()['prediction'],original);self.assertEqual(r.json()['confirmed']['fabric'],'denim')

    def test_unknown_is_saved_and_allows_pipeline(self):
        state=self.prediction();r=self.client.post(self.url+'/confirm',json=self.payload(state,'unknown'));self.assertEqual(r.status_code,200,r.text)
        value=r.json()['confirmed'];self.assertIsNone(value['fabric']);self.assertEqual(value['status'],'unknown');self.assertFalse(value['composition_verified'])
        self.assertEqual(self.client.post(f'/garments/{self.gid}/generate-panels').status_code,200)

    def test_missing_model_has_manual_and_unknown_fallback(self):
        self.mock.side_effect=RuntimeError('model files missing');state=self.prediction();self.assertFalse(state['prediction']['available']);self.assertEqual(state['prediction']['top_three'],[])
        self.assertEqual(self.client.post(self.url+'/confirm',json=self.payload(state,'polyester')).status_code,200)
        state=self.prediction();self.assertEqual(self.client.post(self.url+'/confirm',json=self.payload(state,'unknown')).status_code,200)

    def test_invalid_classifier_output_never_pretends_success(self):
        self.mock.return_value=dict(scores=[dict(fabric='cotton',score=float('nan'))])
        self.assertFalse(self.prediction()['prediction']['available'])

    def test_unknown_score_class_and_invalid_sum_fall_back(self):
        r=output();r['scores'][0]['fabric']='unknown';self.mock.return_value=r;self.assertFalse(self.prediction()['prediction']['available'])
        r=output();r['scores'][0]['score']=.9;self.mock.return_value=r;self.assertFalse(self.prediction()['prediction']['available'])

    def test_missing_weights_cannot_start_worker(self):
        from app.services.model01_client import Model01Client,ROOT
        c=Model01Client(ROOT/'config/model04','model04','04_fabric_classifier.joblib','model04_worker.py','04_class_mapping.json')
        with patch.dict(os.environ,{'ECOSTITCH_MODEL04_WEIGHTS':str(Path(self.temp.name)/'missing.joblib')}):
            with self.assertRaises(RuntimeError):c.start()
        self.assertIsNone(c.process)

    def test_confirmation_acknowledgement_and_supported_class(self):
        s=self.prediction();payload=self.payload(s);payload['review_acknowledged']=False
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)
        self.assertEqual(self.client.post(self.url+'/confirm',json=self.payload(s,'nylon')).status_code,422)

    def test_stale_confirmation_and_regeneration(self):
        s=self.prediction();payload=self.payload(s);self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,200)
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)
        second=self.prediction();self.assertIsNone(second['confirmed']);self.assertNotEqual(second['prediction']['id'],s['prediction']['id'])

    def test_fabric_changes_do_not_rerun_or_invalidate_upstream(self):
        state=self.prediction();before=local_store.get_garment_by_id(self.gid)
        with patch('app.services.model01_client.client.predict',side_effect=AssertionError('unexpected segmentation')) as seg,patch('app.services.model02_client.client.predict',side_effect=AssertionError('unexpected pose')) as pose,patch('app.services.model03_client.client.predict',side_effect=AssertionError('unexpected damage')) as damage:
            self.client.post(self.url+'/confirm',json=self.payload(state,'wool'));self.prediction()
            seg.assert_not_called();pose.assert_not_called();damage.assert_not_called()
        after=local_store.get_garment_by_id(self.gid)
        for key in ['segmentation_confirmation_id','measurement_confirmation_id','damage_confirmation_id']:self.assertEqual(before[key],after[key])

    def test_persistence_history_and_downstream_availability(self):
        state=self.prediction();first=self.client.post(self.url+'/confirm',json=self.payload(state,'denim')).json();self.assertEqual(self.client.get(self.url).json()['confirmed'],first['confirmed'])
        from auth_test_support import confirm_panel_fixture
        confirm_panel_fixture(self.client,self.gid)
        recommendation=self.client.get(f'/local/garments/{self.gid}/recommendations').json()
        self.assertEqual(recommendation['confirmed_fabric']['fabric'],'denim')
        self.client.post(self.url+'/confirm',json=self.payload(first,'silk'))
        with local_store.connection() as db:self.assertEqual(db.execute('select count(*) from fabric_confirmations where garment_id=?',(self.gid,)).fetchone()[0],2)
        self.assertEqual(local_store.get_garment_by_id(self.gid)['confirmed_fabric']['fabric'],'silk')

    def test_fabric_correction_keeps_measured_panel_geometry(self):
        s=self.prediction();self.client.post(self.url+'/confirm',json=self.payload(s));self.client.post(f'/garments/{self.gid}/generate-panels')
        before=local_store.get_garment_by_id(self.gid)['computed_panels'];s=self.client.get(self.url).json()
        self.client.post(self.url+'/confirm',json=self.payload(s,'viscose'));self.assertEqual(before,local_store.get_garment_by_id(self.gid)['computed_panels'])

    def test_owner_scope_for_prediction_confirmation_and_records(self):
        from app.services import auth_service
        s=self.prediction()
        with local_store.connection() as db:db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',('other','other@example.test','Other',None,None,local_store.now()))
        h={'Authorization':'Bearer '+auth_service.issue_session('other')}
        self.assertEqual(self.client.get(self.url,headers=h).status_code,404)
        self.assertEqual(self.client.post(self.url+'/predict',json={},headers=h).status_code,404)
        self.assertEqual(self.client.post(self.url+'/confirm',json=self.payload(s),headers=h).status_code,404)
