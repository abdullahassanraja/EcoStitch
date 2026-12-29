"""Sprint 5 catalogue, damage-aware feasibility and target/source separation."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from app.services import local_store, recommendations as rec


def stock(width=100, height=100, holes=None):
    return dict(id='V1',quantity=1,dimensions_cm=dict(width=width,height=height),
                outline=[[0,0],[1,0],[1,1],[0,1]],holes=holes or [],area_cm2=width*height,
                measurement_confirmation_id='reviewed',measurement_basis='manual')


class Sprint5Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
    def tearDown(self):
        self.env.stop();self.temp.cleanup()
    def garment(self, fabric='denim', panels=None):
        return dict(id='test',garment_type='pants',size_label='M',computed_panels=panels or [stock()],
                    confirmed_fabric=dict(fabric=fabric,status='confirmed' if fabric else 'unknown'))
    def test_library_has_consistent_cut_dimensions_for_all_families(self):
        self.assertTrue({'tote','mini_tote','zipper_pouch','cushion_cover','coaster','bookmark'}<={p['family'] for p in rec.CATALOGUE})
        self.assertEqual(len({p['id'] for p in rec.CATALOGUE}),len(rec.CATALOGUE))
        for product in rec.CATALOGUE:
            self.assertTrue(product['size_label']);self.assertTrue(product['fabric_requirements']['construction'])
            for p in product['pieces']:
                self.assertTrue(p['shape']);self.assertTrue(p['label'])
                self.assertGreater(p['quantity'],0)
                self.assertEqual(p['width_cm'],p['finished_width_cm']+2*p['seam_allowance_cm'])
                self.assertEqual(p['height_cm'],p['finished_height_cm']+2*p['seam_allowance_cm'])
    def test_retired_database_catalogue_does_not_leak_into_recommendations(self):
        rec.products()
        with local_store.connection() as db:
            db.execute('INSERT INTO product_templates VALUES (?,?)',('retired',json.dumps(dict(id='retired'))))
        self.assertEqual({p['id'] for p in rec.products()},{p['id'] for p in rec.CATALOGUE})
    def test_fabric_suitability_and_unknown_are_explicit(self):
        silk=rec.recommend(self.garment('silk'))
        self.assertTrue(any(p['reason']=='fabric_suitability' for p in silk['excluded']))
        self.assertTrue(all(p['family']!='tote' for p in silk['candidates']))
        unknown=rec.recommend(self.garment(None))
        self.assertTrue(unknown['candidates'])
        self.assertTrue(all(p['material_status']=='unknown_requires_manual_check' for p in unknown['candidates']))
    def test_damage_hole_prevents_false_fit_and_does_not_modify_stock(self):
        panels=[stock(22,32,[[[.4,0],[.6,0],[.6,1],[.4,1]]])]
        before=json.dumps(panels,sort_keys=True)
        self.assertIsNone(rec.pack(panels,[rec.piece('Pouch body',20,14,2)]))
        self.assertEqual(json.dumps(panels,sort_keys=True),before)
    def test_dress_back_estimate_is_separate_from_cutting_candidates(self):
        panels = [
            {**stock(25,18),'name':'Bodice'},
            {**stock(10,12),'id':'V2','name':'Skirt'},
        ]
        result = rec.recommend({**self.garment('wool',panels),'garment_type':'maxi_dress'},1)
        self.assertEqual(result['source_area_cm2'],570)
        self.assertEqual(result['estimated_front_back_area_cm2'],1140)
        self.assertIn('coaster',{p['id'] for p in result['candidates']})
        self.assertNotIn('zip_pouch',{p['id'] for p in result['candidates']})
        self.assertIn('zip_pouch',{p['id'] for p in result['back_options']})
        self.assertTrue(all(not row['id'].startswith('back-')
                            for product in result['candidates'] for row in product['layout']))
    def test_no_fit_explains_area_or_geometry_for_all_products(self):
        result=rec.recommend(self.garment(panels=[stock(3,500)]))
        self.assertEqual(result['candidates'],[])
        self.assertEqual(len(result['excluded']),len(rec.CATALOGUE)+len(rec.planning_products())-1)
        self.assertTrue(all(p['reason'] in ('insufficient_area','no_layout_found','fabric_suitability') for p in result['excluded']))
    def test_small_sizes_fit_narrow_leg_stock_without_forcing_regular_sizes(self):
        panels=[stock(18,64),{**stock(19,64),'id':'V2'}]
        result=rec.recommend(self.garment(panels=panels))
        ids={p['id'] for p in result['candidates']}
        self.assertTrue({'small_pouch','cardholder'}<=ids)
        self.assertNotIn('pocket_tote',ids)
        self.assertNotIn('zip_pouch',ids)
    def test_recommendation_does_not_mutate_reviewed_source(self):
        garment=self.garment();before=json.dumps(garment,sort_keys=True)
        result=rec.recommend(garment)
        self.assertEqual(json.dumps(garment,sort_keys=True),before)
        self.assertTrue(result['candidates'])
        self.assertTrue(all(p['required_area_cm2']<=result['available_area_cm2'] for p in result['candidates']))
