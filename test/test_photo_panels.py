import io
import os
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
from auth_test_support import authenticated_client, confirm_garment_fixture, uploaded_confirmed_fixture
from app.main import app
from app.services import local_store
from app.services.photo_panels import split_photo_regions, render_photo_preview, PHOTO_PREVIEW_VERSION


def marked_dress():
    image=Image.new('RGBA',(120,260),(0,0,0,0))
    draw=ImageDraw.Draw(image)
    draw.polygon([(40,15),(80,15),(87,45),(87,245),(33,245),(33,45)],fill=(100,10,30,255))
    draw.polygon([(40,15),(33,45),(22,125),(10,123),(22,35)],fill=(20,140,60,255))
    draw.polygon([(80,15),(98,35),(110,123),(98,125),(87,45)],fill=(30,50,190,255))
    draw.rectangle((40,155,80,175),fill=(230,170,40,255))
    buffer=io.BytesIO();image.save(buffer,format='PNG');return buffer.getvalue()


class PhotoPanelTests(unittest.TestCase):
    def test_each_visible_pixel_is_used_once_without_recoloring_or_stretching(self):
        source,regions,edges,metadata=split_photo_regions(marked_dress(),'maxi_dress')
        original=np.array(source)
        alpha_sum=np.zeros(original.shape[:2],dtype=np.uint16)
        occurrences=np.zeros(original.shape[:2],dtype=np.uint8)
        for region in regions:
            x0,y0,x1,y1=region['bbox'];pixels=np.array(region['image']);visible=pixels[:,:,3]>0
            self.assertEqual(region['image'].size,(x1-x0,y1-y0))
            self.assertTrue(np.array_equal(pixels[:,:,:3][visible],original[y0:y1,x0:x1,:3][visible]))
            alpha_sum[y0:y1,x0:x1]+=pixels[:,:,3]
            occurrences[y0:y1,x0:x1]+=visible.astype(np.uint8)
        self.assertTrue(np.array_equal(alpha_sum,original[:,:,3]))
        self.assertTrue(np.all(occurrences[original[:,:,3]>0]==1))
        self.assertFalse(any('back' in r['name'].lower() for r in regions))
        self.assertEqual(metadata['render_kind'],'photo_regions')

    def test_cut_adjustment_changes_regions_and_cache_identity(self):
        _,first,_,a=split_photo_regions(marked_dress(),'maxi_dress',{'waist_split':.3})
        _,second,_,b=split_photo_regions(marked_dress(),'maxi_dress',{'waist_split':.6})
        self.assertNotEqual(a['cache_key'],b['cache_key'])
        self.assertNotEqual(first[0]['pixel_count'],second[0]['pixel_count'])
        self.assertEqual(sum(r['pixel_count'] for r in first),sum(r['pixel_count'] for r in second))

    def test_empty_image_is_not_replaced_with_invented_fabric(self):
        buffer=io.BytesIO();Image.new('RGBA',(30,40)).save(buffer,format='PNG')
        with self.assertRaises(ValueError):split_photo_regions(buffer.getvalue(),'t_shirt')

    def test_preview_cache_migrates_and_preserves_manual_cuts(self):
        with tempfile.TemporaryDirectory(prefix='ecostitch-photo-test-') as directory,patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':directory}):
            garment=local_store.create_garment(marked_dress(),'maxi_dress','XL')
            local_store.update_garment_status(garment['id'],{'ai_mockup_path':'old-preview.png'})
            with authenticated_client() as client:
                confirm_garment_fixture(client,garment)
                path='/generate-ai-mockup';payload={'garment_id':garment['id']}
                first=client.post(path,json=payload).json()
                self.assertEqual(first['status'],'ready',first)
                self.assertFalse(first['cached'])
                self.assertEqual(first['renderer_version'],PHOTO_PREVIEW_VERSION)
                self.assertNotIn('old-preview',first['mockup_url'])
                self.assertEqual(client.get(first['mockup_url']).status_code,200)
                self.assertTrue(client.post(path,json=payload).json()['cached'])
                updated=client.post(path,json={**payload,'photo_cuts':{'waist_split':.6}}).json()
                self.assertEqual(updated['photo_cuts']['waist_split'],.6)
                self.assertNotEqual(first['mockup_url'],updated['mockup_url'])
                reopened=client.post(path,json=payload).json()
                self.assertTrue(reopened['cached'])
                self.assertEqual(reopened['photo_cuts']['waist_split'],.6)
                reset=client.post(path,json={**payload,'photo_cuts':{}}).json()
                self.assertEqual(reset['photo_cuts']['waist_split'],.4)

    def test_invalid_cut_positions_are_rejected(self):
        client=authenticated_client()
        garment=uploaded_confirmed_fixture(client)
        for cuts in ({'waist_split':2},{'body_left':.7,'body_right':.5},{'unknown':.4}):
            self.assertEqual(client.post('/generate-ai-mockup',json={'garment_id':garment['id'],'photo_cuts':cuts}).status_code,422)
        client.close()


if __name__=='__main__':unittest.main()
