import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from auth_test_support import authenticated_client, confirm_garment_fixture
from app.main import app
from app.services import local_store
from app.services.panel_generator import generate_panels_for_garment
from app.services.panel_geometry import enrich_panels
from app.services.recommendations import recommend, CATALOGUE


class ProductBlueprintTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-blueprint-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
        self.client=authenticated_client()
        image=io.BytesIO();Image.new('RGB',(12,20),'blue').save(image,format='PNG')
        self.garment=local_store.create_garment(image.getvalue(),'pants','M')
        confirm_garment_fixture(self.client,self.garment)
        panels=enrich_panels([{'id':'A1','name':'Body','shape':'rectangle','dimensions_cm':{'width':100,'height':100}},
                              {'id':'A2','name':'Back','shape':'rectangle','dimensions_cm':{'width':100,'height':100}}])
        local_store.update_garment_status(self.garment['id'],{'computed_panels':panels})
        self.base='/local/garments/'+self.garment['id']

    def tearDown(self):
        self.client.close();self.env.stop();self.temp.cleanup()

    def select(self,product='mini_tote'):
        response=self.client.post(self.base+'/selection',json={'product_id':product})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def test_requires_selected_product(self):
        self.assertEqual(self.client.get(self.base+'/product-blueprint').status_code,409)
        self.assertEqual(self.client.get(self.base+'/product-pattern.pdf').status_code,409)
        self.assertEqual(self.client.get('/local/garments/missing/product-pattern.pdf').status_code,404)

    def test_every_catalogue_product_has_complete_consistent_panels_and_exports(self):
        for product in CATALOGUE:
            self.select(product['id'])
            response=self.client.get(self.base+'/product-blueprint')
            self.assertEqual(response.status_code,200,response.text)
            data=response.json()
            self.assertEqual(data['id'],product['id'])
            self.assertEqual(sum(p['quantity'] for p in data['panels']),sum(p['quantity'] for p in product['pieces']))
            self.assertEqual(sum(len(s['placements']) for s in data['layout']),sum(p['quantity'] for p in data['panels']))
            for p in data['panels']:
                self.assertEqual(p['width_cm'],p['finished_width_cm']+2*p['seam_allowance_cm'])
                self.assertEqual(p['height_cm'],p['finished_height_cm']+2*p['seam_allowance_cm'])
            for paper in ('A4','Letter'):
                pdf=self.client.get(self.base+'/product-pattern.pdf',params={'paper':paper})
                if product.get('prototype'):
                    self.assertEqual(pdf.status_code,409,pdf.text)
                    continue
                self.assertEqual(pdf.status_code,200,pdf.text[:100] if pdf.status_code!=200 else '')
                self.assertTrue(pdf.content.startswith(b'%PDF-'))
                self.assertIn(product['id'],pdf.headers['content-disposition'])
            self.assertFalse(data['assembly_instructions_included'])

    def test_changed_source_blocks_export(self):
        self.select()
        local_store.update_garment_status(self.garment['id'],{'computed_panels':generate_panels_for_garment('pants','S')})
        self.assertEqual(self.client.get(self.base+'/product-pattern.pdf').status_code,409)

    def test_persisted_selection_survives_reopen_without_completion(self):
        self.select('zip_pouch')
        self.client.close();self.client=authenticated_client()
        self.assertEqual(self.client.get(self.base+'/product-blueprint').json()['id'],'zip_pouch')
        self.assertEqual(self.client.get('/local/green-meter').json()['completed_upcycles'],0)

    def test_invalid_paper_is_rejected(self):
        self.select()
        self.assertEqual(self.client.get(self.base+'/product-pattern.pdf?paper=A0').status_code,422)

    def test_planned_clothing_can_be_selected_but_not_cut(self):
        response=self.client.post(self.base+'/selection',json={'product_id':'simple_vest'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(response.json()['preview_only'])
        self.assertEqual(self.client.get(self.base+'/product-blueprint').status_code,409)
        self.assertEqual(self.client.put(self.base+'/completion',json={}).status_code,409)
        from app.services.recommendations import fingerprint
        source=local_store.get_garment_by_id(self.garment['id'])
        local_store.update_garment_status(self.garment['id'],{'selected_product':dict(id='simple_vest',loss_percent=10,
            source_fingerprint=fingerprint(source['computed_panels']))})
        self.assertEqual(self.client.get(self.base+'/product-blueprint').status_code,409)
        self.assertEqual(self.client.get(self.base+'/product-pattern.pdf').status_code,409)

    def test_category_compatibility_and_explanations(self):
        garment={**self.garment,'garment_type':'jeans','confirmed_fabric':{'fabric':'silk'},'computed_panels':generate_panels_for_garment('jeans','M')}
        result=recommend(garment)
        self.assertTrue(any(p['id']=='mini_tote' and p['reason']=='fabric_suitability' for p in result['excluded']))
        self.assertTrue(all(p['fit_explanation'] and p['material_note'] for p in result['candidates']))
        self.assertEqual(result['dimension_source'],'sqlite_size_panel_templates')

    def test_database_panel_dimensions_are_used_for_generation_and_area(self):
        original=generate_panels_for_garment('t_shirt','M')
        with local_store.connection() as db:
            row=db.execute('SELECT panels FROM size_panel_templates WHERE garment_type=? AND size_label=?',('t_shirt','M')).fetchone()
            stored=json.loads(row['panels']);stored[0]['dimensions_cm']['width']*=1.5
            db.execute('UPDATE size_panel_templates SET panels=? WHERE garment_type=? AND size_label=?',(json.dumps(stored),'t_shirt','M'))
        updated=generate_panels_for_garment('t_shirt','M')
        self.assertAlmostEqual(updated[0]['area_cm2'],original[0]['area_cm2']*1.5,places=1)
        self.assertEqual(updated[0]['dimensions_cm']['width'],stored[0]['dimensions_cm']['width'])

    def test_current_rules_reject_a_legacy_incompatible_selection(self):
        self.select('mini_tote')
        local_store.update_garment_status(self.garment['id'],{'confirmed_fabric':{'fabric':'silk'}})
        self.assertEqual(self.client.get(self.base+'/product-pattern.pdf').status_code,409)


if __name__=='__main__':unittest.main()
