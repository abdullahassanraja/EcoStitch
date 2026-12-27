"""Model 01 contract tests; fixture predictions do not claim model accuracy."""
import base64
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from fastapi.testclient import TestClient
from auth_test_support import authenticated_client
from app.main import app
from app.services import local_store, model01_client, segmentation


class SegmentationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ecostitch-seg-')
        self.env = patch.dict(os.environ, {'ECOSTITCH_DATA_DIR': self.temp.name, 'SMTP_HOST': ''})
        self.env.start(); self.client = authenticated_client()
        self.image = Image.new('RGB', (80, 100), '#34536E')
        self.mask = np.zeros((100, 80), bool); self.mask[10:90, 10:70] = True
        self.mask[35:45, 35:45] = False
        self.mask_png = base64.b64encode(segmentation.png(Image.fromarray(self.mask.astype('uint8')*255))).decode()
        self.model = dict(category='trousers', confidence=.95, mask_png=self.mask_png, count=1, width=80, height=100)
        self.model_patch = patch('app.services.model01_client.client.predict', return_value=self.model)
        self.model_patch.start()
        self.fallback_patch = patch('app.services.segmentation.rembg_mask', return_value=self.mask)
        self.fallback = self.fallback_patch.start()
        result = self.client.post('/local/garments', json={'image_data': base64.b64encode(segmentation.png(self.image)).decode(),
            'garment_type': 'jeans', 'size_label': 'M'})
        self.assertEqual(result.status_code, 201, result.text)
        self.garment_id = result.json()['id']; self.url = f'/garments/{self.garment_id}/segmentation'

    def tearDown(self):
        self.client.close(); self.model_patch.stop(); self.fallback_patch.stop(); self.env.stop(); self.temp.cleanup()

    def predict(self, strategy='auto'):
        result = self.client.post(self.url+'/predict', json={'strategy':strategy})
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()

    def confirm(self, state=None, **changes):
        state = state or self.predict()
        payload = dict(prediction_id=state['prediction']['id'], category='trousers',
                       expected_confirmation_id=(state.get('confirmed') or {}).get('id'))
        return self.client.post(self.url+'/confirm', json={**payload, **changes})

    def test_prediction_coordinates_holes_and_owned_images(self):
        state = self.predict(); result = state['prediction']
        self.assertEqual(result['coordinate_system'], 'original_image_pixels')
        self.assertEqual((result['width'],result['height']), (80,100))
        self.assertTrue(result['holes']); self.assertEqual(result['category'],'trousers')
        self.assertTrue(result['requires_confirmation']); self.assertFalse(result['fallback'])
        for name in ('mask_url','cutout_url','overlay_url','model_mask_url'):
            self.assertEqual(self.client.get(result[name]).status_code,200)
        self.fallback.assert_not_called()

    def test_confirmation_required_for_panels_preview_pdf_and_recommendations(self):
        self.predict()
        for route in ('/generate-panels','/generate-ai-mockup','/export-pdf'):
            self.assertEqual(self.client.post(route,json={'garment_id':self.garment_id}).status_code,409)
        self.assertEqual(self.client.get(f'/local/garments/{self.garment_id}/recommendations').status_code,409)
        self.assertEqual(self.client.post('/generate-panels',json={}).status_code,409)
        self.assertEqual(self.confirm().status_code,200)
        from auth_test_support import confirm_measurement_fixture
        confirm_measurement_fixture(self.client,self.garment_id)
        response=self.client.post('/generate-panels',json={'garment_id':self.garment_id})
        self.assertEqual(response.status_code,200,response.text)

    def test_category_and_mask_corrections_preserve_original(self):
        state=self.predict(); original=state['original_prediction']
        original_bytes=self.client.get(original['mask_url']).content
        changed=self.mask.copy();changed[15:25,15:25]=False
        encoded=base64.b64encode(segmentation.png(Image.fromarray(changed.astype('uint8')*255))).decode()
        response=self.confirm(state,category='short_sleeve_top',mask_png=encoded)
        self.assertEqual(response.status_code,200,response.text)
        saved=response.json()['confirmed']
        self.assertTrue(saved['mask_edited']);self.assertTrue(saved['category_corrected'])
        self.assertEqual(local_store.get_garment_by_id(self.garment_id)['garment_type'],'t_shirt')
        self.assertEqual(self.client.get(original['mask_url']).content,original_bytes)
        self.assertNotEqual(saved['mask_url'],original['mask_url'])

    def test_reload_keeps_prediction_and_confirmation(self):
        saved=self.confirm().json()
        reopened=self.client.get(self.url).json()
        self.assertEqual(reopened['confirmed'],saved['confirmed'])
        with local_store.connection() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM segmentation_confirmations').fetchone()[0],1)

    def test_regeneration_preserves_history_and_invalidates_confirmation(self):
        first=self.confirm().json(); regenerated=self.predict('yolo_largest')
        self.assertEqual(regenerated['original_prediction']['id'],first['original_prediction']['id'])
        self.assertNotEqual(regenerated['prediction']['id'],first['prediction']['id'])
        self.assertIsNone(regenerated['confirmed'])
        self.assertEqual(self.confirm(first).status_code,409)
        with local_store.connection() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM segmentation_predictions').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT count(*) FROM segmentation_confirmations').fetchone()[0],1)

    def test_stale_confirmation_is_rejected(self):
        state=self.predict()
        self.assertEqual(self.confirm(state).status_code,200)
        self.assertEqual(self.confirm(state).status_code,409)

    def test_low_confidence_and_multiple_garments_offer_fallback(self):
        for change in ({'confidence':.3},{'count':2}):
            with self.subTest(change=change), patch('app.services.model01_client.client.predict',return_value={**self.model,**change}):
                result=self.predict()['prediction']
                self.assertTrue(result['fallback']);self.assertEqual(result['method'],'rembg:u2net')
                self.assertTrue(result['review_reasons']);self.assertIn('model_mask_url',result)

    def test_missing_model_or_no_detection_falls_back(self):
        with patch('app.services.model01_client.client.predict',side_effect=RuntimeError('missing weights')):
            result=self.predict()['prediction']
            self.assertTrue(result['fallback']);self.assertIn('model_unavailable',result['review_reasons'])
        with patch('app.services.model01_client.client.predict',return_value={'mask_png':None,'category':None,'count':0}):
            self.assertIsNone(self.predict()['prediction']['category'])

    def test_explicit_rembg_is_unclassified_and_review_required(self):
        result=self.predict('rembg')['prediction']
        self.assertIsNone(result['confidence']);self.assertIsNone(result['category'])
        self.assertTrue(result['requires_confirmation'])

    def test_fallback_failure_does_not_report_success(self):
        with patch('app.services.segmentation.rembg_mask',side_effect=RuntimeError('failed')):
            self.assertEqual(self.client.post(self.url+'/predict',json={'strategy':'rembg'}).status_code,503)
        self.assertIsNone(self.client.get(self.url).json()['prediction'])

    def test_unknown_category_does_not_unlock_panels(self):
        state=self.confirm(category='other').json()
        self.assertFalse(state['confirmed']['panels_supported'])
        self.assertEqual(self.client.post('/generate-panels',json={'garment_id':self.garment_id}).status_code,409)

    def test_invalid_masks_and_dimensions_are_rejected(self):
        state=self.predict()
        invalid=['broken',base64.b64encode(segmentation.png(Image.new('L',(2,2),255))).decode(),
                 base64.b64encode(segmentation.png(Image.new('L',(80,100),0))).decode()]
        for value in invalid:
            self.assertEqual(self.confirm(state,mask_png=value).status_code,409)
        self.assertIsNone(self.client.get(self.url).json()['confirmed'])

    def test_invalid_input_is_rejected_before_inference(self):
        with self.assertRaises(ValueError):segmentation.read_image(b'not an image')
        self.assertEqual(self.client.post(self.url+'/predict',json={'strategy':'invalid'}).status_code,422)
        self.assertEqual(self.client.post('/local/garments',json={'image_data':'invalid'}).status_code,422)

    def test_other_users_cannot_read_regenerate_confirm_or_read_assets(self):
        state=self.predict(); other=TestClient(app)
        try:
            response=other.post('/auth/register',json={'email':'other@example.test','password':'test-password-1234','name':'Other'})
            self.assertEqual(response.status_code,201)
            self.assertEqual(other.get(self.url).status_code,404)
            self.assertEqual(other.post(self.url+'/predict',json={}).status_code,404)
            self.assertEqual(other.post(self.url+'/confirm',json={'prediction_id':state['prediction']['id'],'category':'trousers'}).status_code,404)
            self.assertEqual(other.get(state['prediction']['mask_url']).status_code,404)
        finally:other.close()

    def test_anonymous_requests_and_foreign_predictions_are_rejected(self):
        anonymous=TestClient(app)
        try:self.assertEqual(anonymous.get(self.url).status_code,401)
        finally:anonymous.close()
        state=self.predict()
        self.assertEqual(self.confirm(state,prediction_id='foreign-prediction').status_code,409)

    def test_completed_projects_cannot_be_regenerated(self):
        self.confirm()
        local_store.update_garment_status(self.garment_id,{'status':'upcycled'})
        self.assertEqual(self.client.post(self.url+'/predict',json={}).status_code,422)

    def test_missing_weight_check_does_not_start_a_worker(self):
        client=model01_client.Model01Client()
        with patch.dict(os.environ,{'ECOSTITCH_MODEL01_WEIGHTS':str(Path(self.temp.name)/'missing.pt')}):
            with self.assertRaises(RuntimeError):client.start()
        self.assertIsNone(client.process)

    def test_worker_start_rejects_changed_weight_checksum(self):
        weights=Path(self.temp.name)/'changed.pt';weights.write_bytes(b'wrong weights')
        with patch.dict(os.environ,{'ECOSTITCH_MODEL01_WEIGHTS':str(weights),'ECOSTITCH_MODEL01_PYTHON':__import__('sys').executable}):
            with self.assertRaisesRegex(RuntimeError,'checksum'):model01_client.Model01Client().start()

    def test_unknown_project_remains_not_found(self):
        self.assertEqual(self.client.get('/local/garments/missing/product-pattern.pdf').status_code,404)
        self.assertEqual(self.client.get('/local/garments/unknown/recommendations').status_code,404)

    def test_category_override_cannot_bypass_confirmation(self):
        self.confirm()
        self.assertEqual(self.client.post('/generate-panels',json={'garment_id':self.garment_id,'garment_type':'t_shirt'}).status_code,409)

    def test_reconfirmation_keeps_old_confirmation_assets(self):
        first=self.confirm().json()
        old=first['confirmed'];old_bytes=self.client.get(old['mask_url']).content
        changed=self.mask.copy();changed[50:70,20:40]=False
        encoded=base64.b64encode(segmentation.png(Image.fromarray(changed.astype('uint8')*255))).decode()
        saved=self.confirm(first,mask_png=encoded)
        self.assertEqual(saved.status_code,200,saved.text)
        self.assertNotEqual(saved.json()['confirmed']['id'],old['id'])
        self.assertEqual(self.client.get(old['mask_url']).content,old_bytes)
        with local_store.connection() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM segmentation_confirmations').fetchone()[0],2)

    def test_concurrent_confirmations_allow_only_one_revision(self):
        from concurrent.futures import ThreadPoolExecutor
        state=self.predict()
        payload={'prediction_id':state['prediction']['id'],'category':'trousers'}
        def submit():
            client=TestClient(app,headers=dict(self.client.headers))
            try:
                return client.post(self.url+'/confirm',json=payload).status_code
            finally:
                client.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses=list(pool.map(lambda _:submit(),range(2)))
        self.assertEqual(sorted(statuses),[200,409])
        with local_store.connection() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM segmentation_confirmations').fetchone()[0],1)


if __name__=='__main__':unittest.main()
