"""Synthetic damage geometry and owned human-review contracts, not detector accuracy."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from auth_test_support import authenticated_client,uploaded_confirmed_fixture,confirm_measurement_fixture
from app.services import damage,damage_store,local_store,model03_client


class DamageGeometryTests(unittest.TestCase):
    def setUp(self):
        self.garment=np.zeros((100,100),bool);self.garment[10:90,10:90]=True
        self.measured=dict(points=[dict(name='crotch',x=50,y=50)],measurements=dict(calibration=dict(homography=np.eye(3).tolist()),mode='manual',basis='synthetic_manual'))

    def test_overlapping_regions_are_counted_once(self):
        a=np.zeros_like(self.garment);a[20:40,20:40]=True;b=np.zeros_like(a);b[30:50,30:50]=True
        result,*_=damage.calculate(self.garment,{'hole':a,'stain':b},self.measured,'trousers',0)
        self.assertEqual(result['damage_union_area_cm2'],700);self.assertEqual(result['visible_usable_area_cm2'],5700)
        self.assertAlmostEqual(sum(p['visible_area_cm2'] for p in result['parts']),5700)

    def test_clearance_is_union_buffer_clipped_to_garment(self):
        mask=np.zeros_like(self.garment);mask[10:20,10:20]=True
        result,_,excluded,usable=damage.calculate(self.garment,{'hole':mask},self.measured,'trousers',2)
        self.assertGreater(result['excluded_with_clearance_cm2'],100);self.assertFalse((excluded&~self.garment).any())
        self.assertFalse((usable&excluded).any())

    def test_empty_and_full_damage(self):
        result,*_=damage.calculate(self.garment,{},self.measured,'trousers',.5);self.assertEqual(result['visible_usable_area_cm2'],6400)
        result,*_=damage.calculate(self.garment,{'hole':self.garment},self.measured,'trousers',0);self.assertEqual(result['visible_usable_area_cm2'],0)

    def test_masks_clipped_to_original_garment(self):
        result=damage.decode({'hole':damage.encode(np.ones_like(self.garment))},self.garment)
        np.testing.assert_array_equal(result['hole'],self.garment)

    def test_existing_measurement_modes_and_projective_clearance(self):
        mask=np.zeros_like(self.garment);mask[30:50,30:50]=True
        for mode,matrix in [('quick',np.diag([.5,.5,1.])),('manual',np.eye(3)),
                            ('accurate',np.array([[.5,0,0],[0,.5,0],[.001,.0005,1.]]))]:
            measured={**self.measured,'measurements':dict(calibration=dict(homography=matrix.tolist()),mode=mode,basis='synthetic_'+mode)}
            plain,*_=damage.calculate(self.garment,{'stain':mask},measured,'trousers',0)
            buffered,_,excluded,_=damage.calculate(self.garment,{'stain':mask},measured,'trousers',.5)
            self.assertEqual(buffered['measurement_mode'],mode)
            self.assertLess(buffered['visible_usable_area_cm2'],plain['visible_usable_area_cm2'])
            self.assertFalse((excluded&~self.garment).any())

    def test_invalid_class_and_dimensions_rejected(self):
        with self.assertRaises(ValueError):damage.decode({'unknown':damage.encode(self.garment)},self.garment)
        with self.assertRaises(ValueError):damage.decode({'hole':damage.encode(np.zeros((3,3),bool))},self.garment)


class DamageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='eco-damage-');self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'SMTP_HOST':''});self.env.start()
        self.client=authenticated_client();self.garment=uploaded_confirmed_fixture(self.client,'jeans',include_damage=False);self.gid=self.garment['id'];self.url=f'/garments/{self.gid}/damage'
        self.model=patch('app.services.model03_client.client.predict',return_value=dict(width=40,height=60,masks={},detections=[]));self.mock=self.model.start()

    def tearDown(self):
        self.model.stop();self.client.close();self.env.stop();self.temp.cleanup()

    def prediction(self):
        r=self.client.post(self.url+'/predict',json={});self.assertEqual(r.status_code,200,r.text);return r.json()

    def payload(self,state):
        return dict(prediction_id=state['prediction']['id'],masks={},clearance_cm=0,review_acknowledged=True,
            expected_confirmation_id=(state.get('confirmed') or {}).get('id'))

    def test_empty_prediction_still_requires_confirmation(self):
        state=self.prediction();self.assertIsNone(state['confirmed']);self.assertEqual(state['prediction']['detections'],[])
        self.assertEqual(self.client.post(f'/garments/{self.gid}/generate-panels').status_code,409)
        r=self.client.post(self.url+'/confirm',json=self.payload(state));self.assertEqual(r.status_code,200,r.text)
        from auth_test_support import confirm_fabric_fixture
        confirm_fabric_fixture(self.client,self.gid)
        self.assertEqual(self.client.post(f'/garments/{self.gid}/generate-panels').status_code,200)

    def test_confirmation_acknowledgement_required(self):
        payload=self.payload(self.prediction());payload['review_acknowledged']=False
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)

    def test_manual_add_edit_remove_and_immutable_original(self):
        state=self.prediction();original=state['prediction'];a=np.zeros((60,40),bool);a[10:20,10:20]=True
        payload=self.payload(state);payload['masks']={'hole':damage.encode(a)}
        r=self.client.post(self.url+'/confirm',json=payload);self.assertEqual(r.status_code,200,r.text);first=r.json()
        self.assertGreater(first['confirmed']['usable']['damage_union_area_cm2'],0)
        payload=self.payload(first);r=self.client.post(self.url+'/confirm',json=payload);self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['confirmed']['usable']['damage_union_area_cm2'],0)
        self.assertEqual(r.json()['prediction'],original)
        with local_store.connection() as db:self.assertEqual(db.execute('select count(*) from damage_confirmations where garment_id=?',(self.gid,)).fetchone()[0],2)

    def test_model_mask_coordinates_and_garment_clipping(self):
        mask=np.ones((60,40),bool);self.mock.return_value=dict(width=40,height=60,masks={'stain':damage.encode(mask)},detections=[dict(category='stain',confidence=.7)])
        state=self.prediction();raw=self.client.get(state['prediction']['raw_stain_url']);self.assertEqual(raw.status_code,200)
        self.assertIn('stain',state['prediction']['mask_urls'])

    def test_failure_offers_manual_selection(self):
        self.mock.side_effect=RuntimeError('missing weights');state=self.prediction();self.assertFalse(state['prediction']['available'])
        self.assertEqual(self.client.post(self.url+'/confirm',json=self.payload(state)).status_code,200)

    def test_missing_weights_do_not_start_worker(self):
        from app.services.model01_client import Model01Client,ROOT
        client=Model01Client(ROOT/'config/model03','model03','03_damage_detection.pt','model03_worker.py','03_class_mapping.json')
        with patch.dict(os.environ,{'ECOSTITCH_MODEL03_WEIGHTS':str(Path(self.temp.name)/'missing.pt')}):
            with self.assertRaises(RuntimeError):client.start()
        self.assertIsNone(client.process)

    def test_stale_save_and_regeneration_invalidate(self):
        state=self.prediction();payload=self.payload(state);self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,200)
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)
        second=self.prediction();self.assertIsNone(second['confirmed']);self.assertNotEqual(second['prediction']['id'],state['prediction']['id'])

    def test_measurement_change_invalidates_damage(self):
        state=self.prediction();self.client.post(self.url+'/confirm',json=self.payload(state))
        confirm_measurement_fixture(self.client,self.gid,include_damage=False)
        changed=self.client.get(self.url).json();self.assertIsNone(changed['prediction']);self.assertIsNone(changed['confirmed'])

    def test_confirmation_invalidates_derived_results(self):
        state=self.prediction();r=self.client.post(self.url+'/confirm',json=self.payload(state));self.assertEqual(r.status_code,200,r.text)
        from auth_test_support import confirm_fabric_fixture
        confirm_fabric_fixture(self.client,self.gid)
        self.client.post(f'/garments/{self.gid}/generate-panels');self.assertTrue(local_store.get_garment_by_id(self.gid)['computed_panels'])
        self.client.post(self.url+'/confirm',json=self.payload(r.json()));self.assertIsNone(local_store.get_garment_by_id(self.gid)['computed_panels'])

    def test_owner_scope(self):
        from app.services import auth_service
        with local_store.connection() as db:db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',('other','other@example.test','Other',None,None,local_store.now()))
        headers={'Authorization':'Bearer '+auth_service.issue_session('other')}
        self.assertEqual(self.client.get(self.url,headers=headers).status_code,404)
        self.assertEqual(self.client.post(self.url+'/predict',json={},headers=headers).status_code,404)

    def test_reload_saved_damage_and_area(self):
        state=self.prediction();payload=self.payload(state);a=np.zeros((60,40),bool);a[10:25,10:25]=True;payload['masks']={'hole':damage.encode(a)}
        saved=self.client.post(self.url+'/confirm',json=payload).json();loaded=self.client.get(self.url).json();self.assertEqual(saved['confirmed'],loaded['confirmed'])
        from auth_test_support import confirm_fabric_fixture
        confirm_fabric_fixture(self.client,self.gid)
        response=self.client.post(f'/garments/{self.gid}/generate-panels');self.assertEqual(response.status_code,200,response.text)
        self.assertAlmostEqual(response.json()['area_summary']['total_panel_area_cm2'],saved['confirmed']['usable']['visible_usable_area_cm2'],delta=.03)
