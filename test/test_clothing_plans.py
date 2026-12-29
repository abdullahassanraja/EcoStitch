"""Clothing planning suggestions remain distinct from approved cutting patterns."""
import unittest
from unittest.mock import patch

from app.services import recommendations, product_blueprint


class ClothingPlanTests(unittest.TestCase):
    def garment(self, width=120, height=120, **extra):
        panel = dict(id='V1', quantity=1, dimensions_cm=dict(width=width, height=height),
                     area_cm2=width*height, outline=[[0, 0], [1, 0], [1, 1], [0, 1]], **extra)
        return dict(id='sample', garment_type='jeans', computed_panels=[panel])

    @patch.object(recommendations, 'products', return_value=[])
    def test_plans_appear_with_complete_nonoverlapping_layout(self, _):
        result = recommendations.recommend(self.garment())
        self.assertEqual({p['id'] for p in result['candidates']}, recommendations.PLANNING_IDS)
        for product in result['candidates']:
            self.assertTrue(product['preview_only'])
            self.assertEqual(product['fit_status'], 'prototype_planning_layout')
            count = sum(len(s['placements']) for s in product['layout'])
            self.assertEqual(count, sum(p['quantity'] for p in product['pieces']))
            with self.assertRaisesRegex(ValueError, 'pattern and fit review'):
                product_blueprint.blueprint(dict(selected_product=product))

    @patch.object(recommendations, 'products', return_value=[])
    def test_small_or_damaged_stock_excludes_plans(self, _):
        self.assertFalse(recommendations.recommend(self.garment(5, 5))['candidates'])
        damaged = self.garment(80, 80, holes=[[[.1, 0], [.9, 0], [.9, 1], [.1, 1]]])
        self.assertFalse(recommendations.recommend(damaged)['candidates'])

    @patch.object(recommendations, 'products', return_value=[])
    def test_fabric_mismatch_excludes_plans(self, _):
        garment = self.garment()
        garment['confirmed_fabric'] = {'fabric': 'wool'}
        result = recommendations.recommend(garment)
        self.assertFalse(result['candidates'])
        self.assertTrue(all(p['reason'] == 'fabric_suitability' for p in result['excluded']))
