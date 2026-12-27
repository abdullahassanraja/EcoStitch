"""Prototype outlines, allowance distance and source-placement coordinates."""
import unittest
import cv2
import numpy as np
from app.services import recommendations as rec


def stock(width=100,height=100):
    return dict(id='V1',name='Visible source',quantity=1,dimensions_cm=dict(width=width,height=height),
                outline=[[0,0],[1,0],[1,1],[0,1]])


class ProductOverlayTests(unittest.TestCase):
    def test_clothing_outlines_are_explicit_prototypes_with_outward_allowances(self):
        products=[p for p in rec.LIBRARY['products'] if p.get('prototype')]
        self.assertEqual({p['id'] for p in products},{'simple_shorts','child_shirt','simple_vest'})
        for product in products:
            self.assertIn('not a production',product['pattern_notice'])
            for piece in product['pieces']:
                if 'cut_outline' not in piece:continue
                dimensions=np.array([piece['width_cm'],piece['height_cm']])
                cut=np.array(piece['cut_outline'],'float32')*dimensions
                self.assertTrue(np.isfinite(cut).all())
                self.assertTrue(((cut>=0)&(cut<=dimensions)).all())
                self.assertGreater(cv2.contourArea(cut.astype('float32')),0)
                for p in np.array(piece['seam_line'])*dimensions:
                    distance=cv2.pointPolygonTest(cut.astype('float32'),tuple(p),True)
                    self.assertAlmostEqual(distance,1,delta=.2,msg=product['id']+' '+piece['name'])
    def test_mirrored_pair_maps_to_different_nonoverlapping_regions(self):
        piece=next(p for p in rec.LIBRARY['products'] if p['id']=='simple_shorts')['pieces'][0]
        layout=rec.pack([stock()], [piece])
        self.assertIsNotNone(layout)
        a,b=layout[0]['placements']
        self.assertFalse(a['mirrored']);self.assertTrue(b['mirrored'])
        self.assertEqual(a['panel_id'],'P1');self.assertEqual(b['panel_id'],'P1')
        np.testing.assert_allclose(b['cut_outline'],[[1-u,v] for u,v in a['cut_outline']])
        self.assertTrue(a['x_cm']+a['width_cm']<=b['x_cm'] or a['y_cm']+a['height_cm']<=b['y_cm'])
    def test_rotation_transforms_the_outline_with_its_cut_rectangle(self):
        outline=[[0,0],[1,0],[.8,1],[0,1]]
        piece=dict(name='Shaped test',width_cm=30,height_cm=10,quantity=1,allow_rotate=True,cut_outline=outline)
        p=rec.pack([stock(12,35)],[piece])[0]['placements'][0]
        self.assertTrue(p['rotated']);self.assertEqual((p['width_cm'],p['height_cm']),(10,30))
        np.testing.assert_allclose(p['cut_outline'],[[1-v,u] for u,v in outline])
