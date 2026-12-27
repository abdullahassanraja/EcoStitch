"""Synthetic geometry truth and real API review contracts; no accuracy claims."""
import base64
import io
import os
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from PIL import Image
from auth_test_support import authenticated_client, uploaded_confirmed_fixture
from app.services import hybrid_panels as hybrid, local_store, panel_store, recommendations, segmentation


def scene(category='short_sleeve_top'):
    mask=np.zeros((240,200),bool);mask[25:220,60:140]=True
    if category != 'sleeveless_dress' and category != 'trousers':mask[25:80,20:180]=True
    if category == 'trousers':mask[115:220,95:105]=False
    raw=[('neck_center',100,25),('hem_center',100,219),('upper_L',65,25),('upper_R',135,25),
         ('sleeve_edge_L',20,60),('sleeve_edge_R',179,60),('hem_L',60,219),('hem_R',139,219),
         ('waist_L',60,25),('waist_R',139,25),('crotch',100,110),('leg_L_outer_hem',60,219),('leg_R_outer_hem',139,219)]
    return mask,[dict(name=n,x=x,y=y,source='user') for n,x,y in raw]


def measured(points, mode='accurate', scale=.2):
    return dict(id='measurement',points=points,measurements=dict(mode=mode,basis={'quick':'approximate_standard_size_template','manual':'manual_dimensions_with_estimated_region_geometry','accurate':'calibrated_planar_estimate'}[mode],calibration=dict(homography=np.diag([scale,scale,1]).tolist())))


class HybridGeometryTests(unittest.TestCase):
    def test_all_five_templates_cover_without_overlap(self):
        for category, template in hybrid.TEMPLATES.items():
            with self.subTest(category=category):
                mask,points=scene(category);parts,meta=hybrid.partition(mask,points,category)
                hybrid.validate(parts,mask,dict(template))
                self.assertEqual(list(parts),[p[0] for p in template]);self.assertTrue(all(v.any() for v in parts.values()))
                self.assertFalse(meta['geometric_fallback'])
                self.assertEqual(sum(m.sum() for m in parts.values()),mask.sum())

    def test_template_alignment_rotates_with_reviewed_anchors(self):
        mask,points=scene();before,_=hybrid.partition(mask,points,'short_sleeve_top')
        # 90-degree clockwise rotation in a square canvas preserves exact pixel truth.
        mask=np.pad(mask,((0,0),(0,40)))
        points=[{**p,'x':239-p['y'],'y':p['x']} for p in points]
        after,meta=hybrid.partition(np.rot90(mask,-1),points,'short_sleeve_top')
        self.assertFalse(meta['geometric_fallback'])
        for key,value in before.items():
            expected=np.rot90(np.pad(value,((0,0),(0,40))),-1)
            # A/B stay in image-side order only when that ordering is established.
            self.assertGreater((expected & after[key]).sum()/max(1,(expected | after[key]).sum()),.95)

    def test_missing_unreliable_and_degenerate_landmarks_use_fallback(self):
        mask,points=scene()
        for candidate in ([],[{**p,'source':'geometric'} for p in points],[{**p,'y':25} for p in points]):
            parts,meta=hybrid.partition(mask,candidate,'short_sleeve_top')
            hybrid.validate(parts,mask,parts);self.assertTrue(meta['geometric_fallback'])

    def test_hanging_long_sleeves_are_not_absorbed_into_body(self):
        mask,points=scene('long_sleeve_top');mask[25:175,20:60]=True;mask[25:175,140:180]=True
        parts,_=hybrid.partition(mask,points,'long_sleeve_top')
        self.assertGreater(parts['V1'][80:175,20:55].mean(),.9)
        self.assertGreater(parts['V2'][80:175,145:180].mean(),.9)
        self.assertGreater(parts['V3'][80:175,65:135].mean(),.9)

    def test_damage_and_clearance_not_reintroduced(self):
        mask,points=scene();parts,_=hybrid.partition(mask,points,'short_sleeve_top')
        excluded=np.zeros_like(mask);excluded[60:110,80:120]=True
        usable=mask & ~excluded;parts={k:v & usable for k,v in parts.items()}
        hybrid.validate(parts,usable,parts)
        self.assertFalse(np.logical_or.reduce(list(parts.values()))[excluded].any())

    def test_validation_rejects_overlap_missing_outside_and_wrong_ids(self):
        mask,points=scene();parts,_=hybrid.partition(mask,points,'short_sleeve_top')
        for kind in ('overlap','missing','outside','ids'):
            bad={k:v.copy() for k,v in parts.items()}
            if kind=='overlap':bad['V1'][150,100]=bad['V3'][150,100]=True
            if kind=='missing':
                for v in bad.values():v[150,100]=False
            if kind=='outside':bad['V1'][0,0]=True
            if kind=='ids':bad['new']=bad.pop('V1')
            with self.subTest(kind=kind),self.assertRaises(ValueError):hybrid.validate(bad,mask,parts)

    def test_known_dimensions_area_texture_and_provenance(self):
        mask=np.zeros((120,120),bool);mask[10:110,20:100]=True
        image=np.zeros((120,120,3),'uint8');yy,xx=np.indices(mask.shape);image[:,:,0]=xx;image[:,:,1]=yy;image[:,:,2]=77
        for mode in ('quick','manual','accurate'):
            panels,assets=hybrid.describe(Image.fromarray(image),mask,{'V1':mask},{'V1':'Body'},measured([],mode),'sleeveless_dress')
            p=panels[0];self.assertEqual(p['dimensions_cm'],{'width':16.,'height':20.})
            self.assertEqual(p['area_cm2'],320.);self.assertEqual(p['measurement_mode'],mode)
            texture=np.array(Image.open(io.BytesIO(assets['texture_V1'])))
            # With exactly 5 px/cm and 0.2 cm/source pixel the source texture is 1:1.
            self.assertEqual(texture.shape,(100,80,4));self.assertTrue((texture[:,:,3]==255).all())
            np.testing.assert_array_equal(texture[20,20,:3],image[30,40])

    def test_holes_and_disconnected_components_are_preserved(self):
        mask=np.zeros((120,140),bool);mask[10:80,10:70]=True;mask[30:45,30:45]=False;mask[90:115,90:135]=True
        panels,assets=hybrid.describe(Image.new('RGB',(140,120),'blue'),mask,{'V1':mask},{'V1':'Body'},measured([]),'sleeveless_dress')
        p=panels[0];self.assertEqual(len(p['components']),2);self.assertEqual(len(p['holes']),1)
        self.assertAlmostEqual(p['area_cm2'],mask.sum()*.04,places=2)
        self.assertIsNone(recommendations.pack(panels,[dict(width_cm=20,height_cm=20,quantity=1,allow_rotate=False,name='Too large')]))
        self.assertIsNotNone(recommendations.pack(panels,[dict(width_cm=3,height_cm=3,quantity=2,allow_rotate=False,name='Small')]))

    def test_exact_notch_is_retained_for_cutting(self):
        mask=np.zeros((110,110),bool);mask[5:105,5:105]=True;mask[5:65,50:52]=False
        panels,_=hybrid.describe(Image.new('RGB',(110,110)),mask,{'V1':mask},{'V1':'Body'},measured([]),'sleeveless_dress')
        self.assertIsNone(recommendations.pack(panels,[dict(width_cm=18,height_cm=18,quantity=1,allow_rotate=False,name='Crosses notch')]))

    def test_perspective_corrected_panel_dimensions(self):
        flat=np.zeros((400,300),'uint8');flat[50:350,50:250]=1
        warp=cv2.getPerspectiveTransform(np.float32([[0,0],[299,0],[299,399],[0,399]]),np.float32([[30,20],[320,40],[350,420],[10,390]]))
        mask=cv2.warpPerspective(flat,warp,(380,450),flags=cv2.INTER_NEAREST)>0
        anchors=cv2.perspectiveTransform(np.float32([[[150,50],[150,349]]]),warp)[0]
        points=[dict(name=n,x=float(p[0]),y=float(p[1]),source='user') for n,p in zip(['neck_center','hem_center'],anchors)]
        measurement=measured(points,scale=.1)
        measurement['measurements']['calibration']['homography']=(np.diag([.1,.1,1])@np.linalg.inv(warp)).tolist()
        panels,_=hybrid.describe(Image.new('RGB',(380,450),'blue'),mask,{'V1':mask},{'V1':'Bodice'},measurement,'sleeveless_dress')
        self.assertAlmostEqual(panels[0]['dimensions_cm']['width'],20,delta=.3)
        self.assertAlmostEqual(panels[0]['dimensions_cm']['height'],30,delta=.3)
        self.assertAlmostEqual(panels[0]['area_cm2'],600,delta=5)


class PanelReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-hybrid-');self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
        self.client=authenticated_client();self.garment=uploaded_confirmed_fixture(self.client);self.id=self.garment['id'];self.url=f'/garments/{self.id}/panels'
    def tearDown(self):self.client.close();self.env.stop();self.temp.cleanup()
    def test_confirmation_gate_and_original_proposal_preserved(self):
        old=self.client.get(self.url).json();proposal=old['prediction']
        regen=self.client.post(self.url+'/predict',json={}).json()
        self.assertIsNone(regen['confirmed']);self.assertEqual(self.client.get(f'/local/garments/{self.id}/recommendations').status_code,409)
        payload=dict(prediction_id=regen['prediction']['id'],review_acknowledged=True,labels={**proposal['labels'],'V3':'Torso corrected'})
        value=self.client.post(self.url+'/confirm',json=payload)
        self.assertEqual(value.status_code,200,value.text);value=value.json()
        self.assertEqual(value['prediction']['labels']['V3'],'Body');self.assertEqual(value['confirmed']['labels']['V3'],'Torso corrected')
        self.assertEqual(self.client.get(f'/local/garments/{self.id}/recommendations').status_code,200)
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)

    def test_manual_boundary_correction_recalculates_area_and_invalidates_selection(self):
        value=self.client.get(self.url).json();original=value['prediction'];confirmed=value['confirmed']
        raw={k:np.array(Image.open(local_store.file_path(v)).convert('L'))>127 for k,v in confirmed['mask_urls'].items()}
        ys,xs=np.where(raw['V3']);y,x=ys[len(ys)//2],xs[len(xs)//2]
        raw['V3'][y,x]=False;raw['V1'][y,x]=True
        masks={k:base64.b64encode(segmentation.png(Image.fromarray(v.astype('uint8')*255))).decode() for k,v in raw.items()}
        local_store.update_garment_status(self.id,{'selected_product':{'id':'stale'}})
        response=self.client.post(self.url+'/confirm',json=dict(prediction_id=original['id'],masks=masks,review_acknowledged=True,expected_confirmation_id=confirmed['id']))
        self.assertEqual(response.status_code,200,response.text)
        before={p['id']:p['area_cm2'] for p in confirmed['panels']};after={p['id']:p['area_cm2'] for p in response.json()['confirmed']['panels']}
        self.assertGreater(after['V1'],before['V1']);self.assertLess(after['V3'],before['V3']);self.assertAlmostEqual(sum(before.values()),sum(after.values()),delta=.03)
        self.assertIsNone(local_store.get_garment_by_id(self.id)['selected_product'])
        self.assertEqual(self.client.get(self.url).json()['prediction'],original)

    def test_ownership_and_stale_upstream(self):
        value=self.client.get(self.url).json();self.assertIsNotNone(value['confirmed'])
        with patch('app.services.auth_service.session_user',return_value={'id':'someone-else','profile_complete':True}):
            self.assertEqual(self.client.get(self.url).status_code,404)
            self.assertEqual(self.client.get(value['prediction']['mask_urls']['V1']).status_code,404)
        original=local_store.get_garment_by_id(self.id)
        for key in ('segmentation_confirmation_id','measurement_confirmation_id','damage_confirmation_id'):
            local_store.update_garment_status(self.id,{key:None})
            value=self.client.get(self.url).json();self.assertIsNone(value['confirmed']);self.assertIsNone(value['prediction'])
            local_store.update_garment_status(self.id,{key:original[key]})
        self.assertIsNotNone(self.client.get(self.url).json()['confirmed'])

    def test_review_acknowledgement_and_label_validation(self):
        value=self.client.get(self.url).json();payload=dict(prediction_id=value['prediction']['id'],expected_confirmation_id=value['confirmed']['id'])
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)
        payload.update(review_acknowledged=True,labels={'V1':''})
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)

    def test_cached_generation_preserves_confirmation_and_selection(self):
        before=self.client.get(self.url).json()
        local_store.update_garment_status(self.id,{'selected_product':{'id':'preserved'}})
        response=self.client.post('/generate-panels',json={'garment_id':self.id})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.client.get(self.url).json(),before)
        self.assertEqual(local_store.get_garment_by_id(self.id)['selected_product'],{'id':'preserved'})

    def test_parent_change_during_save_rejects_old_masks(self):
        before=self.client.get(self.url).json();context=panel_store.context(self.id)
        changed=({**context[0],'damage_confirmation_id':'new-review'},*context[1:])
        with patch('app.services.panel_store.context',return_value=changed):
            response=self.client.post(self.url+'/confirm',json=dict(prediction_id=before['prediction']['id'],
                expected_confirmation_id=before['confirmed']['id'],review_acknowledged=True))
        self.assertEqual(response.status_code,409,response.text)
        self.assertEqual(self.client.get(self.url).json(),before)

    def test_saved_sleeveless_category_uses_two_parts(self):
        from auth_test_support import confirm_measurement_fixture
        mask=np.ones((60,40),bool);category='sleeveless_dress'
        metadata=dict(category=category,confidence=1.,method='synthetic_test_fixture',strategy='auto',
            review_reasons=[],requires_confirmation=True,fallback=False,**segmentation.geometry(mask))
        with patch('app.services.segmentation.predict',return_value=(metadata,segmentation.images(Image.new('RGB',(40,60)),mask),None)):
            response=self.client.post(f'/garments/{self.id}/segmentation/predict',json={})
        self.assertEqual(response.status_code,200,response.text)
        response=self.client.post(f'/garments/{self.id}/segmentation/confirm',json=dict(prediction_id=response.json()['prediction']['id'],category=category))
        self.assertEqual(response.status_code,200,response.text)
        confirm_measurement_fixture(self.client,self.id)
        value=self.client.get(self.url).json()
        self.assertEqual(value['confirmed']['category'],category)
        self.assertEqual([p['name'] for p in value['confirmed']['panels']],['Bodice','Skirt'])
