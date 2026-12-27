"""Catalogue completeness, fail-closed activation and actual damage-aware fit."""
from copy import deepcopy
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from app.services import recommendations as rec, local_store
from app.services.product_library import LIBRARY, CATALOGUE, activation_errors

EXPECTED={
 'Bags':{'tote','mini_tote','zipper_pouch','pencil_case','coin_purse','drawstring_bag','sling_bag','phone_sleeve'},
 'Clothing':{'vest','crop_top','sleeveless_top','shorts','mini_skirt','cropped_jacket','bolero_jacket','apron'},
 'Wearable accessories':{'fingerless_gloves','mittens','socks','beanie','headband','scrunchie','scarf','bucket_hat'},
 'Home accessories':{'cushion_cover','placemat','coaster','table_runner','fabric_basket','oven_mitt','tissue_holder','wall_organizer'},
 'Scrap products':{'keychain','bookmark','cardholder','fabric_bracelet','patchwork_patch','glasses_case','cable_organizer','denim_flower'}}


class ProductCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def test_all_requested_families_have_metadata_and_no_fabricated_planned_sizes(self):
        self.assertEqual(len({p['id'] for p in LIBRARY['products']}),len(LIBRARY['products']))
        for category,families in EXPECTED.items():
            self.assertTrue(families<={p['family'] for p in LIBRARY['products'] if p['category']==category})
        for p in LIBRARY['products']:
            for key in ('size_label','pieces','fabric_requirements','stretch_requirements','additional_supplies','difficulty','validation','status'):
                self.assertTrue(p[key],p['id']+' '+key)
            self.assertFalse(p['validation']['physical_sample_tested'])
            if p['status']=='planned':
                self.assertFalse(p['recommendation_enabled']);self.assertTrue(activation_errors(p));self.assertTrue(p['planning_reason'])
    def test_every_active_entry_has_complete_reviewed_geometry(self):
        self.assertEqual(len(CATALOGUE),12)
        for p in CATALOGUE:
            self.assertEqual(activation_errors(p),[],p['id'])
            self.assertFalse(p.get('prototype',False))
            for piece in p['pieces']:
                self.assertEqual(piece['shape'],'rectangle')
                self.assertGreater(piece['width_cm']*piece['height_cm'],0)
    def test_activation_fails_closed_for_missing_or_tampered_requirements(self):
        for key,value in [('status','planned'),('recommendation_enabled',False),('prototype',True),('validation',{}),
                          ('stretch_requirements',{'mode':'required'}),('fabric_requirements',{})]:
            p=deepcopy(CATALOGUE[0]);p[key]=value;self.assertTrue(activation_errors(p),key)
        for key,value in [('quantity',0),('quantity',True),('width_cm',float('nan')),('height_cm',-1),('seam_allowance_cm',None),('shape','bodice')]:
            p=deepcopy(CATALOGUE[0]);p['pieces'][0][key]=value;self.assertTrue(activation_errors(p),key)
    def test_planned_and_stale_database_entries_never_recommend(self):
        active={p['id'] for p in rec.products()}
        with local_store.connection() as db:
            for p in LIBRARY['products']:
                db.execute('INSERT OR REPLACE INTO product_templates VALUES (?,?)',(p['id'],json.dumps(p)))
        self.assertEqual({p['id'] for p in rec.products()},active)
        self.assertTrue(active.isdisjoint({p['id'] for p in LIBRARY['products'] if p['status']=='planned'}))
    def test_every_active_template_has_feasible_complete_nonoverlapping_stock_layout(self):
        stock=dict(id='V1',quantity=1,dimensions_cm=dict(width=120,height=120),outline=[[0,0],[1,0],[1,1],[0,1]])
        for product in CATALOGUE:
            layout=rec.pack([stock],product['pieces']);self.assertIsNotNone(layout,product['id'])
            placements=[p for s in layout for p in s['placements']]
            self.assertEqual(len(placements),sum(p['quantity'] for p in product['pieces']))
            for i,p in enumerate(placements):
                self.assertGreaterEqual(p['x_cm'],0);self.assertLessEqual(p['x_cm']+p['width_cm'],120)
                self.assertGreaterEqual(p['y_cm'],0);self.assertLessEqual(p['y_cm']+p['height_cm'],120)
                for q in placements[i+1:]:
                    self.assertFalse(p['x_cm']<q['x_cm']+q['width_cm'] and p['x_cm']+p['width_cm']>q['x_cm'] and p['y_cm']<q['y_cm']+q['height_cm'] and p['y_cm']+p['height_cm']>q['y_cm'])
    def test_new_small_product_cannot_cross_confirmed_damage(self):
        stock=dict(id='V1',quantity=1,dimensions_cm=dict(width=12,height=24),outline=[[0,0],[1,0],[1,1],[0,1]],
                   holes=[[[.45,0],[.55,0],[.55,1],[.45,1]]])
        product=next(p for p in CATALOGUE if p['id']=='coaster')
        self.assertIsNone(rec.pack([stock],product['pieces']))
    def test_planned_entry_cannot_activate_by_changing_status_alone(self):
        p=deepcopy(next(p for p in LIBRARY['products'] if p['family']=='oven_mitt'))
        p.update(status='active',recommendation_enabled=True)
        self.assertTrue(activation_errors(p))
        p=deepcopy(CATALOGUE[0]);p['validation']['checks']=[]
        self.assertIn('validation_checks_missing',activation_errors(p))
