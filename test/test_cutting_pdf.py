"""Measurement-dependent master export; no physical accuracy claim."""
import re
import unittest
from app.services.product_blueprint import pattern_pdf
from app.services.product_library import CATALOGUE


class CuttingPDFTests(unittest.TestCase):
    def test_estimated_overviews_omit_full_size_masters_for_both_papers(self):
        product=next(p for p in CATALOGUE if p['id']=='small_pouch')
        data={**product,'panels':[{**product['pieces'][0],'id':'P1'}],
            'garment_type':'t_shirt','size_label':'M','source_area_cm2':1000,'available_area_cm2':900,
            'required_area_cm2':240,'loss_percent':10,'measurement_basis':'approximate_standard_size_template',
            'measurement_mode':'quick','measurement_note':'QUICK MODE ESTIMATE',
            'layout':[dict(id='V1.C1:1',width_cm=30,height_cm=30,outline=[[0,0],[1,0],[1,1],[0,1]],
                placements=[dict(piece_id='1:1',name='Body',x_cm=0,y_cm=0,width_cm=12,height_cm=10)])]}
        for paper in ('A4','Letter'):
            estimated=pattern_pdf({**data,'full_size_patterns':False},paper)
            calibrated=pattern_pdf({**data,'full_size_patterns':True,'measurement_mode':'accurate'},paper)
            pages=lambda raw:len(re.findall(rb'/Type /Page\b',raw))
            self.assertEqual(pages(estimated),2)
            self.assertGreater(pages(calibrated),pages(estimated))
            self.assertTrue(estimated.startswith(b'%PDF'))
            self.assertEqual(calibrated.count(b'/XObject <<'),pages(calibrated))
            self.assertEqual(estimated.count(b'/XObject <<'),pages(estimated))
