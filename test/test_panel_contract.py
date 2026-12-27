"""Core contracts needed before area-based product filtering."""
import math
import io
import unittest
import tempfile
import os
from unittest.mock import patch

from auth_test_support import authenticated_client, uploaded_confirmed_fixture
from PIL import Image
from app.main import app
from app.services.panel_generator import generate_panels_for_garment, SUPPORTED_GARMENTS, SIZE_SCALE_FACTORS
from app.services.panel_geometry import enrich_panels, summarize_area
from app.services.mockup_provider import render_garment_split_panels


class PanelContractTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-panels-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name});self.env.start()
    def tearDown(self):
        self.env.stop();self.temp.cleanup()

    def test_known_rectangle_and_trapezoid_areas(self):
        rectangle = {'name': 'Stock', 'shape': 'rectangle', 'dimensions_cm': {'width': 10, 'height': 20}}
        taper = {'name': 'Sleeve', 'shape': 'trapezoid', 'dimensions_cm': {'width': 10, 'height': 20, 'top_width': 10, 'bottom_width': 6}}
        panels = enrich_panels([rectangle, taper])
        self.assertEqual([p['area_cm2'] for p in panels], [200, 160])
        self.assertEqual(summarize_area(panels)['total_panel_area_m2'], .036)

    def test_all_templates_have_valid_geometry_and_no_layout_overlap(self):
        for garment in SUPPORTED_GARMENTS:
            for size in SIZE_SCALE_FACTORS:
                with self.subTest(garment=garment, size=size):
                    panels = generate_panels_for_garment(garment, size)
                    self.assertEqual(len({p['id'] for p in panels}), len(panels))
                    for p in panels:
                        self.assertTrue(math.isfinite(p['area_cm2']) and p['area_cm2'] > 0)
                        d = p['dimensions_cm']
                        self.assertLessEqual(p['area_cm2'], d['width'] * d['height'] + .01)
                        self.assertTrue(all(0 <= x <= 1 and 0 <= y <= 1 for x, y in p['outline']))
                        r = p['normalized_rect']
                        self.assertTrue(0 <= r['x'] < r['x']+r['w'] <= 1)
                        self.assertTrue(0 <= r['y'] < r['y']+r['h'] <= 1)
                    for i, p in enumerate(panels):
                        for q in panels[i+1:]:
                            a, b = p['normalized_rect'], q['normalized_rect']
                            overlap = (min(a['x']+a['w'], b['x']+b['w']) > max(a['x'], b['x']) and
                                       min(a['y']+a['h'], b['y']+b['h']) > max(a['y'], b['y']))
                            self.assertFalse(overlap)

    def test_larger_size_has_larger_area(self):
        for garment in SUPPORTED_GARMENTS:
            areas = [summarize_area(generate_panels_for_garment(garment, size))['total_panel_area_cm2'] for size in SIZE_SCALE_FACTORS]
            self.assertEqual(areas, sorted(areas))
            self.assertEqual(len(set(areas)), len(areas))

    def test_multiple_pieces_count_towards_total_area(self):
        panels = generate_panels_for_garment('maxi_dress', 'M')
        skirt = next(p for p in panels if p['name'] == 'Main Skirt Tier')
        self.assertEqual(skirt['quantity'], 2)
        expected = round(sum(p['area_cm2'] * p['quantity'] for p in panels), 2)
        self.assertEqual(summarize_area(panels)['total_panel_area_cm2'], expected)

    def test_fabric_preview_supports_every_garment_without_external_ai(self):
        source = io.BytesIO()
        Image.new('RGBA', (60, 80), '#34536E').save(source, format='PNG')
        for garment in SUPPORTED_GARMENTS:
            panels = generate_panels_for_garment(garment, 'M')
            image = render_garment_split_panels(source.getvalue(), panels, garment)
            with Image.open(io.BytesIO(image)) as preview:
                self.assertEqual(preview.size, (1200, 675))

    def test_api_reports_estimates_and_rejects_unsupported_inputs(self):
        client = authenticated_client()
        for garment in SUPPORTED_GARMENTS:
            saved=uploaded_confirmed_fixture(client,garment)
            result = client.post('/generate-panels', json={'garment_id':saved['id'],'garment_type': garment, 'size_label': 'M'})
            self.assertEqual(result.status_code, 200)
            data = result.json()
            self.assertEqual(data['area_summary'], summarize_area(data['computed_panels']))
            self.assertFalse(data['area_summary']['fit_verified'])
        for invalid in ({'garment_type': 'coat'}, {'size_label': 'INVALID'}):
            expected=409 if 'garment_type' in invalid else 422
            self.assertEqual(client.post('/generate-panels', json={'garment_id':saved['id'],**invalid}).status_code, expected)

    def test_pdf_accepts_canonical_panels(self):
        client = authenticated_client()
        for garment in SUPPORTED_GARMENTS:
            saved=uploaded_confirmed_fixture(client,garment)
            panels = generate_panels_for_garment(garment, 'M')
            result = client.post('/export-pdf', json={'garment_id':saved['id'],'garment_type': garment, 'panels': panels})
            self.assertEqual(result.status_code, 200)
            self.assertTrue(result.content.startswith(b'%PDF-'))

    def test_preprocess_failure_is_not_reported_as_success(self):
        client = authenticated_client()
        response = client.post('/garments/preprocess-image', json={'image_data': 'not-an-image'})
        self.assertGreaterEqual(response.status_code, 400)


if __name__ == '__main__':
    unittest.main()
