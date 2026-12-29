"""Synthetic geometry/calibration and owned persistence tests; no physical accuracy claims."""
import base64
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from PIL import Image
from auth_test_support import authenticated_client, uploaded_confirmed_fixture
from app.services import calibration, landmarks, measurement_store, measurements, segmentation


def scene():
    image=np.full((700,900,3),255,'uint8')
    marker=cv2.aruco.generateImageMarker(calibration.dictionary(),23,100)
    image[80:180,80:180]=marker[:,:,None]
    mask=np.zeros((700,900),bool);mask[220:620,250:550]=True
    image[mask]=[30,90,150]
    return Image.fromarray(image),mask


class CalibrationTests(unittest.TestCase):
    def test_quick_maxi_uses_full_dress_length(self):
        image,mask=scene()
        anchors=[('upper_L',250,220),('upper_R',549,220),('neck_center',400,220),
                 ('hem_L',250,619),('hem_R',549,619),('hem_center',400,619)]
        points=[dict(name=name,x=x,y=y) for name,x,y in anchors]
        chart=[{'size_label':'M','dimensions':{'panel_width_cm':48,'panel_height_cm':40}}]
        with patch.object(measurements.local_store,'size_chart',return_value=chart):
            result=measurements.calculate(image,mask,points,'sleeveless_dress','maxi_dress','M')
        self.assertEqual(result['dimensions_cm']['length_cm'],128.)
        self.assertEqual(result['calibration']['template_scope'],'full_dress')
        self.assertTrue(result['approximate'])

    def test_printable_marker_has_physical_size_and_instructions(self):
        svg=calibration.printable_svg()
        for text in ('210mm','297mm','5 cm','100%','same plane'):self.assertIn(text,svg)

    def test_known_frontoparallel_dimensions_and_area(self):
        image,mask=scene();c=calibration.detect(image,mask,True)
        xy=calibration.transform([[250,220],[550,620]],c['homography'])
        np.testing.assert_allclose(xy[1]-xy[0],[15,20],atol=.25)
        self.assertAlmostEqual(calibration.area_cm2(mask,c['homography']),300,delta=8)

    def test_known_perspective_dimensions(self):
        image,mask=scene()
        src=np.array([[0,0],[899,0],[899,699],[0,699]],'float32')
        dst=np.array([[40,30],[850,60],[890,650],[10,680]],'float32')
        warp=cv2.getPerspectiveTransform(src,dst)
        photo=Image.fromarray(cv2.warpPerspective(np.array(image),warp,(900,700),borderValue=(255,255,255)))
        warped_mask=cv2.warpPerspective(mask.astype('uint8'),warp,(900,700),flags=cv2.INTER_NEAREST)>0
        c=calibration.detect(photo,warped_mask,True)
        actual=calibration.transform(calibration.transform([[250,220],[550,620]],warp),c['homography'])
        np.testing.assert_allclose(actual[1]-actual[0],[15,20],atol=.5)
        self.assertAlmostEqual(calibration.area_cm2(warped_mask,c['homography']),300,delta=15)

    def test_accurate_mode_calculates_dimensions_and_disjoint_part_area(self):
        image,mask=scene()
        xy=[('waist_L',250,220),('waist_center',400,220),('waist_R',549,220),('crotch',400,400),
            ('leg_L_outer_hem',250,619),('leg_L_inner_hem',350,619),('leg_R_inner_hem',450,619),('leg_R_outer_hem',549,619)]
        points=[dict(name=n,x=x,y=y,source='synthetic') for n,x,y in xy]
        result=measurements.calculate(image,mask,points,'trousers','jeans','M','accurate',plane_confirmed=True)
        self.assertAlmostEqual(result['dimensions_cm']['flat_waist_width_cm'],14.95,delta=.25)
        self.assertAlmostEqual(result['visible_area_cm2'],300,delta=8)
        self.assertAlmostEqual(sum(p['visible_area_cm2'] for p in result['parts']),result['visible_area_cm2'],delta=.03)

    def test_missing_marker_rejected(self):
        image,mask=scene();image=Image.new('RGB',image.size,'white')
        with self.assertRaisesRegex(ValueError,'marker'):calibration.detect(image,mask,True)

    def test_plane_not_confirmed_rejected(self):
        with self.assertRaisesRegex(ValueError,'Confirm'):calibration.detect(*scene(),False)

    def test_wrong_id_rejected(self):
        image,mask=scene();a=np.array(image);a[80:180,80:180]=cv2.aruco.generateImageMarker(calibration.dictionary(),5,100)[:,:,None]
        with self.assertRaises(ValueError):calibration.detect(Image.fromarray(a),mask,True)

    def test_multiple_markers_rejected(self):
        image,mask=scene();a=np.array(image);a[80:180,650:750]=a[80:180,80:180]
        with self.assertRaises(ValueError):calibration.detect(Image.fromarray(a),mask,True)

    def test_marker_overlapping_mask_rejected(self):
        image,mask=scene();mask[80:180,80:180]=True
        with self.assertRaisesRegex(ValueError,'overlaps'):calibration.detect(image,mask,True)

    def test_small_marker_rejected(self):
        image,mask=scene();a=np.array(image);a[80:180,80:180]=255;a[80:110,80:110]=cv2.aruco.generateImageMarker(calibration.dictionary(),23,30)[:,:,None]
        with self.assertRaises(ValueError):calibration.detect(Image.fromarray(a),mask,True)

    def test_hole_area_not_counted(self):
        mask=np.ones((100,100),bool);mask[20:40,20:40]=False
        self.assertAlmostEqual(calibration.area_cm2(mask,np.diag([.5,.5,1])),2400)

    def test_invalid_projective_transform_rejected(self):
        with self.assertRaises(ValueError):calibration.transform([[0,0]],np.zeros((3,3)))

    def test_downstream_fit_does_not_fill_a_segmented_hole(self):
        from app.services.recommendations import pack
        panel=dict(id='V1',dimensions_cm=dict(width=10,height=10),outline=[[0,0],[1,0],[1,1],[0,1]],
            holes=[[[.3,.3],[.7,.3],[.7,.7],[.3,.7]]])
        target=[dict(width_cm=8,height_cm=8,quantity=1,piece_id='one',name='test',allow_rotate=False)]
        self.assertIsNone(pack([panel],target))
        self.assertIsNotNone(pack([{**panel,'holes':[]}],target))


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='eco-measure-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'SMTP_HOST':''});self.env.start()
        self.model=patch('app.services.model02_client.client.predict',side_effect=RuntimeError('fixture missing model'));self.model.start()
        self.client=authenticated_client();self.garment=uploaded_confirmed_fixture(self.client,'jeans',include_measurements=False);self.gid=self.garment['id'];self.url=f'/garments/{self.gid}/measurements'

    def tearDown(self):
        self.client.close();self.model.stop();self.env.stop();self.temp.cleanup()

    def prediction(self):
        response=self.client.post(self.url+'/predict',json={});self.assertEqual(response.status_code,200,response.text);return response.json()

    def payload(self,state):
        return dict(prediction_id=state['prediction']['id'],points=state['prediction']['points'],mode='quick',
            expected_confirmation_id=state['confirmed']['id'] if state.get('confirmed') else None)

    def test_geometric_fallback_class_mapping(self):
        p=self.prediction()['prediction'];self.assertEqual(len(p['points']),8)
        self.assertEqual(p['raw_class'],'8');self.assertTrue(all(p['source']=='geometric' for p in p['points']))
        self.assertIn('waist_L',{p['name'] for p in p['points']})

    def test_quick_standard_size_is_explicitly_approximate(self):
        response=self.client.post(self.url+'/preview',json=self.payload(self.prediction()));self.assertEqual(response.status_code,200,response.text)
        result=response.json()['measurements'];self.assertTrue(result['approximate']);self.assertIn('template',result['basis']);self.assertGreater(result['visible_area_cm2'],0)

    def test_manual_dimensions_and_area(self):
        payload=self.payload(self.prediction());payload.update(mode='manual',manual={'width_cm':39,'height_cm':59})
        response=self.client.post(self.url+'/preview',json=payload);self.assertEqual(response.status_code,200,response.text)
        result=response.json()['measurements'];self.assertEqual(result['visible_area_cm2'],2400.)

    def test_invalid_manual_and_missing_marker(self):
        payload=self.payload(self.prediction());payload.update(mode='manual',manual={'width_cm':0,'height_cm':50})
        self.assertEqual(self.client.post(self.url+'/preview',json=payload).status_code,409)
        payload.update(mode='accurate',plane_confirmed=True)
        self.assertEqual(self.client.post(self.url+'/preview',json=payload).status_code,409)
        self.assertEqual(self.client.post(self.url+'/preview',json={**payload,'mode':'quick'}).status_code,200)

    def test_correction_changes_measurements_and_persists_original(self):
        state=self.prediction();payload=self.payload(state);before=self.client.post(self.url+'/preview',json=payload).json()
        original=json.dumps(state['prediction']['points'],sort_keys=True)
        payload['points'][0]['x']+=2
        after=self.client.post(self.url+'/preview',json=payload);self.assertEqual(after.status_code,200,after.text)
        self.assertNotEqual(before['measurements']['dimensions_cm'],after.json()['measurements']['dimensions_cm'])
        saved=self.client.post(self.url+'/confirm',json=payload);self.assertEqual(saved.status_code,200,saved.text)
        reloaded=self.client.get(self.url).json();self.assertEqual(json.dumps(reloaded['prediction']['points'],sort_keys=True),original)
        self.assertEqual(reloaded['confirmed']['points'][0]['source'],'user')

    def test_stale_confirmation_rejected(self):
        payload=self.payload(self.prediction());self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,200)
        self.assertEqual(self.client.post(self.url+'/confirm',json=payload).status_code,409)

    def test_regeneration_invalidates_and_retains_history(self):
        first=self.prediction();self.client.post(self.url+'/confirm',json=self.payload(first))
        second=self.prediction();self.assertIsNone(second['confirmed']);self.assertNotEqual(first['prediction']['id'],second['prediction']['id'])
        from app.services import local_store
        with local_store.connection() as db:self.assertEqual(db.execute('select count(*) from measurement_predictions where garment_id=?',(self.gid,)).fetchone()[0],2)

    def test_segmentation_change_invalidates_measurements(self):
        state=self.prediction();self.client.post(self.url+'/confirm',json=self.payload(state))
        from auth_test_support import confirm_damage_fixture
        confirm_damage_fixture(self.client,self.gid)
        self.assertEqual(self.client.post(f'/garments/{self.gid}/generate-panels').status_code,200)
        from auth_test_support import confirm_garment_fixture
        confirm_garment_fixture(self.client,self.garment,include_measurements=False)
        result=self.client.get(self.url).json();self.assertIsNone(result['prediction']);self.assertIsNone(result['confirmed'])
        from app.services import local_store
        garment=local_store.get_garment_by_id(self.gid)
        self.assertIsNone(garment['computed_panels']);self.assertIsNone(garment['area_summary'])

    def test_part_regions_are_disjoint_and_only_visible(self):
        state=self.prediction();_,seg,photo,mask=measurement_store.context(self.gid)
        regions=measurements.part_masks(mask,state['prediction']['points'],'trousers')
        total=sum(region.astype(int) for region in regions.values());np.testing.assert_array_equal(total,mask.astype(int))
        self.assertEqual(set(regions),{'left_leg','right_leg','waist_and_seat'})

    def test_point_outside_or_wrong_mapping_rejected(self):
        payload=self.payload(self.prediction());payload['points'][0]['x']=-1
        self.assertEqual(self.client.post(self.url+'/preview',json=payload).status_code,409)
        payload['points']=payload['points'][1:];self.assertEqual(self.client.post(self.url+'/preview',json=payload).status_code,409)

    def test_downstream_confirmation_gate(self):
        state=self.prediction();self.assertEqual(self.client.post(f'/garments/{self.gid}/generate-panels').status_code,409)
        self.client.post(self.url+'/confirm',json=self.payload(state))
        from auth_test_support import confirm_damage_fixture
        confirm_damage_fixture(self.client,self.gid)
        response=self.client.post(f'/garments/{self.gid}/generate-panels')
        self.assertEqual(response.status_code,200,response.text)
        panels=response.json()['computed_panels']
        self.assertTrue(all(p['quantity']==1 and p['name'] in ('Leg A','Leg B','Upper Section') for p in panels))
        measured=self.client.get(self.url).json()['confirmed']['measurements']['visible_area_cm2']
        self.assertAlmostEqual(response.json()['area_summary']['total_panel_area_cm2'],measured,delta=.03)
        recommendation=self.client.get(f'/local/garments/{self.gid}/recommendations').json()
        self.assertEqual(recommendation['dimension_source'],'confirmed_visible_regions')
        self.assertEqual(recommendation['measurement_basis'],'approximate_standard_size_template')

    def test_model_detection_used_when_reliable(self):
        base=self.prediction()['prediction'];raw=dict(width=40,height=60,detections=[dict(class_id=2,confidence=.9,box=[0,0,39,59],points=[[0,0,0]]*16)])
        for p in base['points']:raw['detections'][0]['points'][landmarks.SCHEMA['slot_order'].index(p['name'])]=[p['x'],p['y'],.9]
        with patch('app.services.model02_client.client.predict',return_value=raw):
            result=self.prediction()['prediction'];self.assertTrue(all(p['source']=='model02b' for p in result['points']))

    def test_foreign_owner_is_denied(self):
        from app.services import auth_service, local_store
        with local_store.connection() as db:db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',('foreign','foreign@example.test','Foreign',None,None,local_store.now()))
        token=auth_service.issue_session('foreign');headers={'Authorization':'Bearer '+token}
        self.assertEqual(self.client.get(self.url,headers=headers).status_code,404)
        self.assertEqual(self.client.post(self.url+'/predict',headers=headers,json={}).status_code,404)

    def test_download_marker(self):
        r=self.client.get('/measurement-marker.svg');self.assertEqual(r.status_code,200);self.assertIn('attachment',r.headers['content-disposition'])
