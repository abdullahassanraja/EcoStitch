"""Owned, persisted Sprint 6 cutting workflow and dependency invalidation."""
import io
import os
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from auth_test_support import authenticated_client,confirm_garment_fixture
from app.services import local_store


class CuttingAPITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
        self.client=authenticated_client();yy,xx=np.indices((400,300))
        rgb=np.stack([40+(xx//8%2)*80,70+(yy//8%2)*70,np.full_like(xx,140)],axis=-1).astype('uint8')
        buffer=io.BytesIO();Image.fromarray(rgb).save(buffer,format='PNG')
        garment=local_store.create_garment(buffer.getvalue(),'t_shirt','M');self.id=garment['id']
        confirm_garment_fixture(self.client,garment)
        response=self.client.post(f'/local/garments/{self.id}/selection',json={'product_id':'small_pouch'})
        self.assertEqual(response.status_code,200,response.text)
        self.base=f'/garments/{self.id}/cutting-review'
    def tearDown(self):self.client.close();self.env.stop();self.temp.cleanup()
    def generate(self):
        response=self.client.post(self.base,json={});self.assertEqual(response.status_code,200,response.text)
        return response.json()
    def test_persisted_assets_confirmation_and_both_pdf_papers(self):
        source=local_store.get_garment_by_id(self.id)
        self.assertTrue(self.client.get(self.base).json()['requires_generation'])
        value=self.generate();record=value['preview']
        self.assertFalse(value['confirmed']);self.assertEqual(len(record['patches']),2)
        for key in ('overlay_url','patch_sheet_url','mockup_url','blank_mockup_url'):
            response=self.client.get(record['assets'][key]);self.assertEqual(response.status_code,200);self.assertTrue(response.content.startswith(b'\x89PNG'))
        overlay = f'/garments/{self.id}/cutting-photo-overlay.png?preview_id={record["id"]}'
        response = self.client.get(overlay)
        self.assertEqual(response.status_code, 200, response.text if not response.is_success else '')
        with Image.open(io.BytesIO(response.content)) as rendered:
            self.assertEqual(rendered.size, (300, 400))
        self.assertEqual(self.client.get(overlay.replace(record['id'], 'stale')).status_code, 409)
        self.assertEqual(self.client.get(self.base).json(),value)
        self.assertEqual(self.client.get(f'/garments/{self.id}/cutting-pattern.pdf').status_code,409)
        self.assertEqual(self.client.post(self.base+'/confirm',json={'preview_id':record['id']}).status_code,422)
        result=self.client.post(self.base+'/confirm',json={'preview_id':record['id'],'review_acknowledged':True})
        self.assertTrue(result.json()['confirmed'],result.text)
        for paper in ('A4','Letter'):
            response=self.client.get(f'/garments/{self.id}/cutting-pattern.pdf?paper={paper}')
            self.assertEqual(response.status_code,200,response.text[:80]);self.assertTrue(response.content.startswith(b'%PDF'))
        after=local_store.get_garment_by_id(self.id)
        for key in ('computed_panels','selected_product','segmentation_confirmation_id','measurement_confirmation_id','damage_confirmation_id','fabric_confirmation_id','panel_confirmation_id'):
            self.assertEqual(source.get(key),after.get(key))
        self.assertEqual(record['measurement_mode'],'quick');self.assertIn('Approximate',record['scale_note'])
        self.assertFalse(record['full_size_patterns'])
    def test_invalid_adjustment_preserves_last_layout_and_stale_write_rejected(self):
        record=self.generate()['preview']
        changes=[dict(stock_id=p['stock_id'],piece_id=p['piece_id'],x_cm=999,y_cm=p['y_cm'],rotated=False) for p in record['patches']]
        self.assertEqual(self.client.post(self.base,json={'placements':changes,'expected_preview_id':record['id']}).status_code,422)
        changes[0]['x_cm']=400;changes[1]['x_cm']=0
        self.assertEqual(self.client.post(self.base,json={'placements':changes,'expected_preview_id':record['id']}).status_code,409)
        self.assertEqual(self.client.get(self.base).json()['preview']['id'],record['id'])
        self.assertEqual(self.client.post(self.base,json={}).status_code,409)
        changes=[dict(stock_id=p['stock_id'],piece_id=p['piece_id'],x_cm=p['x_cm'],y_cm=p['y_cm'],rotated=p['rotated']) for p in record['patches']]
        response=self.client.post(self.base,json={'placements':changes,'expected_preview_id':record['id']})
        self.assertEqual(response.status_code,200,response.text)
        self.assertNotEqual(response.json()['preview']['id'],record['id'])
    def test_upstream_or_selection_change_invalidates_preview_and_export(self):
        record=self.generate()['preview']
        from app.services import product_mockup
        old=product_mockup.SCENES['small_pouch']
        with patch.dict(product_mockup.SCENES,{'small_pouch':{**old,'version':99}}):
            self.assertIsNone(self.client.get(self.base).json()['preview'])
        self.assertEqual(self.client.get(self.base).json()['preview']['id'],record['id'])
        original=local_store.get_garment_by_id(self.id)['damage_confirmation_id']
        local_store.update_garment_status(self.id,{'damage_confirmation_id':None})
        self.assertEqual(self.client.get(self.base).status_code,409)
        local_store.update_garment_status(self.id,{'damage_confirmation_id':original})
        local_store.update_garment_status(self.id,{'selected_product':None})
        self.assertIsNone(self.client.get(self.base).json()['preview'])
        self.assertEqual(self.client.post(self.base+'/confirm',json={'preview_id':record['id'],'review_acknowledged':True}).status_code,409)
        self.assertEqual(self.client.get(f'/garments/{self.id}/cutting-pattern.pdf').status_code,409)
    def test_other_account_cannot_access_records_or_assets(self):
        record=self.generate()['preview']
        with patch('app.services.auth_service.session_user',return_value={'id':'other','profile_complete':True}):
            self.assertEqual(self.client.get(self.base).status_code,404)
            self.assertEqual(self.client.post(self.base,json={}).status_code,404)
            self.assertEqual(self.client.get(record['assets']['mockup_url']).status_code,404)
            self.assertEqual(self.client.get(f'/garments/{self.id}/cutting-photo-overlay.png?preview_id={record["id"]}').status_code,404)
    def test_export_rejects_a_source_revision_race(self):
        record=self.generate()['preview']
        self.client.post(self.base+'/confirm',json={'preview_id':record['id'],'review_acknowledged':True})
        def changed(*args,**kwargs):
            local_store.update_garment_status(self.id,{'selected_product':None})
            return b'%PDF-stale-test'
        with patch('app.services.product_blueprint.pattern_pdf',side_effect=changed):
            response=self.client.get(f'/garments/{self.id}/cutting-pattern.pdf')
        self.assertEqual(response.status_code,409,response.text)
