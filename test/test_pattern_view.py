"""Illustration truth, texture safety and isolation from actual cutting feasibility."""
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from PIL import Image
from auth_test_support import authenticated_client, uploaded_confirmed_fixture
from app.services import local_store, pattern_view, recommendations


def photograph():
    yy,xx=np.indices((240,200));rgb=np.full((240,200,3),[240,30,200],'uint8')
    usable=np.zeros((240,200),bool);usable[20:225,35:170]=True;usable[85:110,70:100]=False
    rgb[usable]=np.column_stack([(xx[usable]//6%2)*70+25,(yy[usable]//6%2)*80+80,np.full(usable.sum(),160)])
    return Image.fromarray(rgb),usable


class PatternGeometryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-patterns-');self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def test_all_five_categories_have_expected_distinct_ids_and_shapes(self):
        expected={'short_sleeve_top':['Body · front','Body · back','Sleeve A','Sleeve B'],
            'long_sleeve_top':['Body · front','Body · back','Sleeve A','Sleeve B'],
            'trousers':['Leg A · front','Leg B · front','Leg A · back','Leg B · back','Waistband'],
            'sleeved_dress':['Bodice · front','Bodice · back','Skirt · front','Skirt · back','Sleeve A','Sleeve B'],
            'sleeveless_dress':['Bodice · front','Bodice · back','Skirt · front','Skirt · back']}
        for category,names in expected.items():
            with self.subTest(category=category):
                parts=pattern_view.templates(category,'M')
                self.assertEqual([p['name'] for p in parts],names);self.assertEqual(len({p['id'] for p in parts}),len(parts))
                for p in parts:
                    self.assertFalse(p['counted_as_available_fabric']);self.assertEqual(p['quantity'],1)
                    self.assertTrue(all(0<=u<=1 and 0<=v<=1 for u,v in p['outline']))
                    d=p['dimensions_cm'];self.assertGreater(p['area_cm2'],0);self.assertLessEqual(p['area_cm2'],d['width']*d['height']+.02)
                    self.assertFalse(p['production_pattern_verified']);self.assertFalse(p['seam_allowance_included'])
        short=pattern_view.templates('short_sleeve_top','M');long=pattern_view.templates('long_sleeve_top','M')
        self.assertGreater(long[2]['dimensions_cm']['height'],short[2]['dimensions_cm']['height']*2)

    def test_confirmed_measurements_and_unreliable_sleeve_fallback(self):
        measured=dict(points=[dict(name=n,source='user') for n in ('upper_L','sleeve_edge_L')],measurements=dict(
            mode='manual',basis='manual_dimensions_with_estimated_region_geometry',dimensions_cm=dict(length_cm=80,upper_width_cm=45,hem_width_cm=50,left_sleeve_cm=27,right_sleeve_cm=99)))
        parts=pattern_view.templates('short_sleeve_top','M',measured)
        self.assertEqual(parts[0]['dimensions_cm'],dict(width=50,height=80))
        self.assertEqual(parts[2]['dimensions_cm']['height'],27)
        self.assertEqual(parts[3]['dimensions_cm']['height'],22)
        self.assertEqual(parts[3]['height_source'],'standard_size_fallback')
        self.assertTrue(all(p['measurement_mode']=='manual' for p in parts))

    def test_standard_size_fallback_scales_without_hidden_layers(self):
        for category in pattern_view.TYPES:
            small=pattern_view.templates(category,'S');large=pattern_view.templates(category,'L')
            self.assertEqual([p['id'] for p in small],[p['id'] for p in large])
            self.assertGreater(sum(p['area_cm2'] for p in large),sum(p['area_cm2'] for p in small))
            self.assertTrue(all(p['quantity']==1 for p in large))

    def test_partial_or_invalid_measurements_do_not_override_valid_width(self):
        measured=dict(points=[],measurements=dict(mode='quick',basis='approximate',dimensions_cm=dict(upper_width_cm=41,hem_width_cm=float('nan'))))
        body=pattern_view.templates('short_sleeve_top','M',measured)[0]
        self.assertEqual(body['dimensions_cm']['width'],41)
        self.assertEqual(body['height_source'],'V0_standard_size')

    def test_texture_is_exact_safe_photo_rectangle_excluding_damage_and_background(self):
        image,mask=photograph();swatch,meta=pattern_view.sample_texture(image,mask,np.diag([.2,.2,1]))
        self.assertTrue(meta['available']);x0,y0,x1,y1=meta['source_rect_px']
        self.assertTrue(mask[y0:y1,x0:x1].all())
        np.testing.assert_array_equal(np.asarray(swatch),np.asarray(image)[y0:y1,x0:x1])
        self.assertAlmostEqual(meta['cm_per_pixel'],.2,places=6)

    def test_texture_sampling_prefers_uniform_fabric_over_broad_photo_folds(self):
        image=np.full((160,240,3),185,'uint8')
        image[:,:100]=np.linspace(80,230,100,dtype='uint8')[None,:,None]
        mask=np.zeros((160,240),bool);mask[5:155,5:235]=True
        patch,meta=pattern_view.sample_texture(Image.fromarray(image),mask)
        self.assertTrue(meta['available']);self.assertLess(float(np.asarray(patch).var()),1)
        np.testing.assert_array_equal(np.asarray(patch)[0,0],[185,185,185])

    def test_plain_panels_and_white_sheet_for_all_categories(self):
        image,mask=photograph();allowed={(255,255,255)}
        for category in pattern_view.TYPES:
            value,assets=pattern_view.build(image,mask,category,'M')
            self.assertFalse(value['counted_as_available_fabric']);self.assertEqual(value['view_kind'],'illustrative_patterns')
            sheet=np.asarray(Image.open(io.BytesIO(assets['pattern_sheet'])))
            np.testing.assert_array_equal(sheet[-1,-1],[255,255,255])
            rectangles=[]
            for p in value['panels']:
                rgba=np.asarray(Image.open(io.BytesIO(assets['pattern_'+p['id']])).convert('RGBA'))
                if p['kind'] != 'waistband': self.assertTrue((rgba[:,:,3]==0).any())
                self.assertTrue((rgba[:,:,3]==255).any())
                # Ignore the dark boundary: every interior is plain white, with no photograph pixels.
                colors={tuple(c) for c in rgba[rgba[:,:,3]==255,:3]}
                self.assertTrue(colors-{(38,56,44)} <= allowed)
                r=p['layout_cm'];self.assertEqual(r['width'],p['dimensions_cm']['width']);self.assertEqual(r['height'],p['dimensions_cm']['height'])
                rectangles.append(r)
            for i,a in enumerate(rectangles):
                for b in rectangles[i+1:]:
                    self.assertFalse(a['x']<b['x']+b['width'] and a['x']+a['width']>b['x'] and a['y']<b['y']+b['height'] and a['y']+a['height']>b['y'])

    def test_plain_patterns_do_not_depend_on_available_texture(self):
        for mask in (np.zeros((20,20),bool),np.eye(20,dtype=bool)):
            value,assets=pattern_view.build(Image.new('RGB',(20,20),'magenta'),mask,'short_sleeve_top','M')
            self.assertFalse(value['texture']['available']);self.assertEqual(value['texture']['style'],'plain')
            self.assertIn('pattern_sheet',assets)

    def test_rejects_wrong_image_coordinates_or_category(self):
        with self.assertRaises(ValueError):pattern_view.sample_texture(Image.new('RGB',(30,20)),np.ones((20,20),bool))
        with self.assertRaises(ValueError):pattern_view.templates('coat','M')

    def test_squat_quick_bodice_uses_taller_v0_proportion_without_changing_measurements(self):
        measured=dict(points=[],measurements=dict(mode='quick',basis='approximate',dimensions_cm=dict(upper_width_cm=25.3,hem_width_cm=42.2,length_cm=32.2)))
        before=json.dumps(measured,sort_keys=True)
        parts=pattern_view.templates('sleeveless_dress','M',measured)
        self.assertGreater(parts[0]['dimensions_cm']['height'],20)
        self.assertAlmostEqual(parts[0]['dimensions_cm']['height']/parts[0]['dimensions_cm']['width'],40/48,places=3)
        self.assertEqual(parts[0]['height_source'],'V0_aspect_ratio_fallback')
        self.assertGreater(parts[2]['dimensions_cm']['height'],40)
        self.assertEqual(json.dumps(measured,sort_keys=True),before)
        for mode in ('manual','accurate'):
            measured['measurements']['mode']=mode
            part=pattern_view.templates('sleeveless_dress','M',measured)[0]
            self.assertAlmostEqual(part['dimensions_cm']['height'],32.2*40/128,places=2)
            self.assertNotEqual(part['height_source'],'V0_aspect_ratio_fallback')

    def test_front_and_back_are_distinct_illustrations_not_extra_available_material(self):
        for category in pattern_view.TYPES:
            parts=pattern_view.templates(category,'M');front=next(p for p in parts if p['pattern_side']=='front');back=next(p for p in parts if p['pattern_side']=='back')
            self.assertNotEqual(front['id'],back['id']);self.assertNotEqual(front['outline'],back['outline'])
            self.assertFalse(back['photo_side_verified']);self.assertIn('not observed',back['surface_note'])
            self.assertTrue(all(p['counted_as_available_fabric'] is False for p in parts))

    def test_illustrative_pieces_are_explicitly_rejected_as_cutting_stock(self):
        panels=pattern_view.templates('short_sleeve_top','M')
        with self.assertRaisesRegex(ValueError,'Illustrative'):
            recommendations.pack(panels,[dict(name='Invalid stock use',width_cm=1,height_cm=1,quantity=1,allow_rotate=False)])
        with self.assertRaisesRegex(ValueError,'Illustrative'):
            recommendations.recommend(dict(id='not-stock',computed_panels=panels))


class PatternAPITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-pattern-api-');self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
        self.client=authenticated_client();self.garment=uploaded_confirmed_fixture(self.client);self.id=self.garment['id'];self.url=f'/garments/{self.id}/panels/patterns'
    def tearDown(self):self.client.close();self.env.stop();self.temp.cleanup()
    def test_pattern_view_does_not_change_cutting_stock_feasibility_or_confirmations(self):
        before=local_store.get_garment_by_id(self.id);fingerprint=recommendations.fingerprint(before['computed_panels'])
        products=self.client.get(f'/local/garments/{self.id}/recommendations').json()
        response=self.client.get(self.url);self.assertEqual(response.status_code,200,response.text);value=response.json()
        self.assertEqual(value['measurement_confirmation_id'],before['measurement_confirmation_id'])
        self.assertEqual(local_store.get_garment_by_id(self.id),before)
        self.assertEqual(recommendations.fingerprint(local_store.get_garment_by_id(self.id)['computed_panels']),fingerprint)
        self.assertEqual(self.client.get(f'/local/garments/{self.id}/recommendations').json(),products)
        for p in value['panels']:
            image=self.client.get(p['image_url']);self.assertEqual(image.status_code,200);self.assertEqual(image.headers['content-type'],'image/png')
        self.assertEqual(self.client.get(self.url).json(),value)
    def test_pattern_assets_and_endpoint_are_owner_scoped(self):
        value=self.client.get(self.url).json()
        with patch('app.services.auth_service.session_user',return_value={'id':'other','profile_complete':True}):
            self.assertEqual(self.client.get(self.url).status_code,404)
            self.assertEqual(self.client.get(value['panels'][0]['image_url']).status_code,404)
    def test_stale_measurements_require_upstream_review(self):
        local_store.update_garment_status(self.id,{'measurement_confirmation_id':None})
        self.assertEqual(self.client.get(self.url).status_code,409)
