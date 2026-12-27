import base64
import io
import os
import tempfile
import unittest
from collections import Counter
from unittest.mock import patch
from PIL import Image
from auth_test_support import authenticated_client, confirm_garment_fixture
from app.main import app
from app.services import local_store
from app.services.panel_generator import generate_panels_for_garment, SUPPORTED_GARMENTS, SIZE_SCALE_FACTORS
from app.services.recommendations import contains_rectangle, pack, piece, recommend


class ImpactRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-impact-test-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
        self.client=authenticated_client()
        image=io.BytesIO();Image.new('RGB',(20,30),'blue').save(image,format='PNG');self.image=image.getvalue()

    def tearDown(self):
        self.client.close();self.env.stop();self.temp.cleanup()

    def garment(self, generate=True):
        garment=local_store.create_garment(self.image,'jeans','M')
        confirm_garment_fixture(self.client,garment)
        if generate:
            panels=generate_panels_for_garment('jeans','M')
            garment=local_store.update_garment_status(garment['id'],{'computed_panels':panels})
        else:
            # The shared fixture now exercises panel confirmation; remove its
            # generated geometry to preserve this test's missing-source scenario.
            garment=local_store.update_garment_status(garment['id'],{'computed_panels':None})
        return garment

    def selected(self):
        garment=self.garment()
        response=self.client.post(f"/local/garments/{garment['id']}/selection",json={'product_id':'mini_tote'})
        self.assertEqual(response.status_code,200,response.text)
        return garment['id']

    def test_green_meter_starts_at_zero_and_does_not_count_upload_or_selection(self):
        identifier=self.selected()
        summary=self.client.get('/local/green-meter').json()
        self.assertEqual(summary['total_kg'],0)
        self.assertEqual(summary['completed_upcycles'],0)
        self.assertEqual(local_store.get_garment_by_id(identifier)['selected_product']['id'],'mini_tote')

    def test_three_jeans_completion_events_report_six_kg_once(self):
        identifiers=[self.selected() for _ in range(3)]
        for identifier in identifiers:
            endpoint=f'/local/garments/{identifier}/completion'
            self.assertEqual(self.client.put(endpoint,json={}).status_code,200)
            self.assertEqual(self.client.put(endpoint,json={}).status_code,200)
        summary=self.client.get('/local/green-meter').json()
        self.assertEqual(summary['total_kg'],6)
        self.assertEqual(summary['completed_upcycles'],3)
        self.assertEqual(summary['estimated_events'],3)
        self.client.put(f'/local/garments/{identifiers[0]}/completion',json={'weight_kg':.5})
        self.assertEqual(self.client.get('/local/green-meter').json()['total_kg'],4.5)
        self.client.delete(f'/local/garments/{identifiers[0]}/completion')
        self.client.delete(f'/local/garments/{identifiers[0]}/completion')
        summary=self.client.get('/local/green-meter').json()
        self.assertEqual(summary['total_kg'],4)
        self.assertEqual(summary['completed_upcycles'],2)

    def test_completion_requires_selection_and_rejects_invalid_weights(self):
        garment=self.garment()
        self.assertEqual(self.client.put(f"/local/garments/{garment['id']}/completion",json={}).status_code,409)
        for weight in (-1,0,21,'NaN'):
            self.assertEqual(self.client.put(f"/local/garments/{garment['id']}/completion",json={'weight_kg':weight}).status_code,422)

    def test_concave_stock_rejects_rectangle_even_with_all_four_corners_inside(self):
        polygon=[[0,0],[10,0],[10,10],[6,10],[6,4],[4,4],[4,10],[0,10]]
        self.assertFalse(contains_rectangle(polygon,2,2,6,6))
        self.assertTrue(contains_rectangle(polygon,0,0,4,4))

    def test_area_only_is_not_sufficient_for_a_product(self):
        narrow=[{'id':'A1','quantity':1,'dimensions_cm':{'width':10,'height':100},'outline':[[0,0],[1,0],[1,1],[0,1]]}]
        self.assertIsNone(pack(narrow,[piece('Square',18,18)]))
        garment=self.garment();response=recommend(garment)
        self.assertTrue(any(p['id']=='cushion_cover' and p['reason']=='no_layout_found' for p in response['excluded']))
        self.assertGreater(response['available_area_cm2'],3420)
        rejected=self.client.post(f"/local/garments/{garment['id']}/selection",json={'product_id':'cushion_cover'})
        self.assertEqual(rejected.status_code,409)

    def test_every_positive_layout_is_contained_nonoverlapping_and_complete(self):
        for garment_type in SUPPORTED_GARMENTS:
            for size in SIZE_SCALE_FACTORS:
                garment={'id':'test','computed_panels':generate_panels_for_garment(garment_type,size)}
                result=recommend(garment,15)
                for product in result['candidates']:
                    self.assertLessEqual(product['required_area_cm2'],result['available_area_cm2'])
                    self.assertEqual(Counter(p['name'] for stock in product['layout'] for p in stock['placements']),Counter({p['name']:p['quantity'] for p in product['pieces']}))
                    for stock in product['layout']:
                        polygon=[[u*stock['width_cm'],v*stock['height_cm']] for u,v in stock['outline']]
                        for index,p in enumerate(stock['placements']):
                            self.assertTrue(contains_rectangle(polygon,p['x_cm'],p['y_cm'],p['width_cm'],p['height_cm']))
                            for q in stock['placements'][index+1:]:
                                overlap=p['x_cm']<q['x_cm']+q['width_cm'] and p['x_cm']+p['width_cm']>q['x_cm'] and p['y_cm']<q['y_cm']+q['height_cm'] and p['y_cm']+p['height_cm']>q['y_cm']
                                self.assertFalse(overlap)

    def test_missing_source_and_invalid_reserve_are_explicit_errors(self):
        garment=self.garment(False)
        self.assertEqual(self.client.get(f"/local/garments/{garment['id']}/recommendations").status_code,409)
        self.assertEqual(self.client.get(f"/local/garments/{garment['id']}/recommendations?loss_percent=90").status_code,422)
        self.assertEqual(self.client.get('/local/garments/unknown/recommendations').status_code,404)

    def test_completed_source_cannot_be_changed_until_completion_is_undone(self):
        identifier=self.selected();self.client.put(f'/local/garments/{identifier}/completion',json={})
        changed=self.client.post('/generate-panels',json={'garment_id':identifier,'garment_type':'t_shirt','size_label':'M'})
        self.assertEqual(changed.status_code,409)


if __name__=='__main__':unittest.main()
