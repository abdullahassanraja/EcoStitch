"""Pixel-truth extraction, damage validation and shared mockup coverage."""
import unittest
from copy import deepcopy
import numpy as np
import cv2
from PIL import Image
from app.services import cutting_geometry as geo,product_mockup,recommendations as rec
from app.services.product_library import CATALOGUE


def fixture():
    yy,xx=np.indices((650,650));rgb=np.full((650,650,3),(255,0,255),'uint8')
    mask=np.zeros((650,650),bool);mask[25:626,25:626]=True
    rgb[mask]=np.column_stack([40+(xx[mask]//8%2)*70,70+(yy[mask]//8%2)*80,np.full(mask.sum(),130)])
    panel=dict(id='V1',name='Source',quantity=1,dimensions_cm=dict(width=120,height=120),
        components=[dict(dimensions_cm=dict(width=120,height=120),outline=[[0,0],[1,0],[1,1],[0,1]])])
    stock=dict(id='V1.C1:1',source_id='V1',name='Source',low=np.array([5.,5.]),span=np.array([120.,120.]),
        width_cm=120.,height_cm=120.,polygon=[[0,0],[120,0],[120,120],[0,120]],holes=[],
        plane=np.diag([.2,.2,1.]),mask=mask)
    return Image.fromarray(rgb),mask,panel,{stock['id']:stock}


class CuttingGeometryTests(unittest.TestCase):
    def test_panel_map_uses_saved_geometry_and_keeps_damage_white(self):
        layout=[dict(id='V1',source_id='V1',name='Body',width_cm=100,height_cm=100,
            outline=[[0,0],[1,0],[1,1],[0,1]],holes=[[[.6,.6],[.9,.6],[.9,.9],[.6,.9]]],
            placements=[dict(piece_id='1:1',x_cm=10,y_cm=10,width_cm=20,height_cm=20)])]
        diagram=geo.panel_map(layout)
        self.assertEqual(diagram.getpixel((145,125)),(204,255,0))
        self.assertEqual(diagram.getpixel((310,290)),(255,255,255))
        self.assertEqual(diagram.tobytes(),geo.panel_map(layout).tobytes())

    def test_every_active_product_extracts_complete_real_patches_and_renders(self):
        photo,mask,panel,stocks=fixture();allowed={tuple(c) for c in np.asarray(photo)[mask]}
        for product in CATALOGUE:
            with self.subTest(product=product['id']):
                layout=geo.validate(rec.pack([panel],product['pieces']),product,stocks)
                patches,details,overlay=geo.extract(photo,mask,stocks,layout)
                self.assertEqual(len(patches),sum(p['quantity'] for p in product['pieces']))
                for patch in patches.values():self.assertTrue({tuple(c) for c in np.asarray(patch).reshape(-1,3)}<=allowed)
                for p in details:
                    self.assertEqual(len(p['photo_quad']),4)
                    self.assertGreaterEqual(min(x for x,y in p['photo_quad']),25)
                mockup,masks,mapping=product_mockup.render(product['id'],patches)
                self.assertEqual(mockup.size,tuple(product_mockup.SCENES[product['id']]['canvas']))
                np.testing.assert_array_equal(np.asarray(mockup)[0,0],[255,255,255])
                self.assertFalse(np.all(np.asarray(mockup)==[255,0,255],axis=-1).any())
                self.assertEqual({m['patch_id'] for m in mapping},set(patches))
                self.assertTrue(masks);self.assertNotEqual(overlay.size,photo.size)
                self.assertEqual(overlay.tobytes(),geo.panel_map(layout).tobytes())
                self.assertEqual(geo.patch_sheet(patches,product).width,1000)
    def test_damage_overlap_missing_and_duplicate_panels_rejected(self):
        _,_,panel,stocks=fixture();product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        layout=rec.pack([panel],product['pieces'])
        duplicate=deepcopy(layout);duplicate[0]['placements'][1].update(duplicate[0]['placements'][0])
        with self.assertRaises(ValueError):geo.validate(duplicate,product,stocks)
        missing=deepcopy(layout);missing[0]['placements'].pop()
        with self.assertRaises(ValueError):geo.validate(missing,product,stocks)
        overlap=deepcopy(layout);overlap[0]['placements'][1].update(x_cm=0,y_cm=0)
        with self.assertRaisesRegex(ValueError,'overlap'):geo.validate(overlap,product,stocks)
        stocks['V1.C1:1']['holes']=[[[1,1],[3,1],[3,3],[1,3]]]
        with self.assertRaisesRegex(ValueError,'unavailable'):geo.validate(layout,product,stocks)
    def test_pixel_check_rejects_damage_not_represented_by_supplied_polygon(self):
        photo,mask,panel,stocks=fixture();product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        layout=geo.validate(rec.pack([panel],product['pieces']),product,stocks);mask[30:40,30:40]=False
        with self.assertRaisesRegex(ValueError,'outside confirmed'):geo.extract(photo,mask,stocks,layout)
    def test_rotation_respects_catalogue_and_normalizes_patch_orientation(self):
        photo,mask,panel,stocks=fixture();product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        layout=rec.pack([panel],product['pieces']);layout[0]['placements'][0]['rotated']=True
        with self.assertRaisesRegex(ValueError,'Rotation'):geo.validate(layout,product,stocks)
        rotated=deepcopy(product)
        rotated['pieces'][0]['allow_rotate']=True
        layout=geo.validate(layout,rotated,stocks)
        patches,_,_=geo.extract(photo,mask,stocks,layout)
        self.assertGreater(patches['1:1'].width,patches['1:1'].height)
    def test_missing_mockup_patch_is_an_explicit_error(self):
        with self.assertRaisesRegex(ValueError,'missing'):product_mockup.render('small_pouch',{})
        with self.assertRaisesRegex(ValueError,'no verified'):product_mockup.render('oven_mitt',{})
    def test_alternate_packing_is_valid_and_uses_different_photo_locations(self):
        photo,mask,panel,stocks=fixture();product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        first=geo.validate(rec.pack([panel],product['pieces']),product,stocks)
        alternate=geo.validate(rec.pack([panel],product['pieces'],reverse=True),product,stocks)
        self.assertNotEqual(first,alternate)
        patches,details,_=geo.extract(photo,mask,stocks,alternate)
        self.assertEqual(len(patches),2);self.assertGreater(details[0]['x_cm'],0)
    def test_perspective_extraction_maps_known_plane_points_to_original_pixels(self):
        photo,mask,panel,stocks=fixture();stock=stocks['V1.C1:1']
        photo_corners=np.array([[30,30],[620,50],[600,620],[45,600]],'float32')
        plane_corners=np.array([[5,5],[125,5],[125,125],[5,125]],'float32')
        stock['plane']=cv2.getPerspectiveTransform(photo_corners,plane_corners)
        product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        layout=geo.validate(rec.pack([panel],product['pieces']),product,stocks)
        patches,details,_=geo.extract(photo,mask,stocks,layout)
        np.testing.assert_allclose(details[0]['photo_quad'][0],photo_corners[0],atol=1e-4)
        p=layout[0]['placements'][0];patch=patches[p['piece_id']]
        point=np.array([[[5+p['width_cm']/(2*patch.width),5+p['height_cm']/(2*patch.height)]]],'float32')
        xy=cv2.perspectiveTransform(point,np.linalg.inv(stock['plane']))[0,0]
        np.testing.assert_array_equal(np.asarray(patch)[0,0],np.asarray(photo)[round(float(xy[1])),round(float(xy[0]))])
