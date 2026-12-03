from unittest.mock import patch
import os
import unittest
import test_orders


class ModerationTests(unittest.TestCase):
    setUp=test_orders.OrderTests.setUp
    tearDown=test_orders.OrderTests.tearDown
    def report(self):
        r=self.buyer.post('/marketplace/listings/'+self.listing['id']+'/reports',json={'reason':'misleading','details':'Photos do not match description.'})
        self.assertEqual(r.status_code,201,r.text)
        return r.json()
    def test_reporting_deduplicates_and_keeps_listing_visible(self):
        a=self.report();b=self.report();self.assertEqual(a['id'],b['id'])
        self.assertEqual(self.other.get('/marketplace/listings/'+self.listing['id']).status_code,200)
        self.assertEqual(self.seller.post('/marketplace/listings/'+self.listing['id']+'/reports',json={'reason':'other'}).status_code,409)
    def test_queue_is_admin_only_and_does_not_expose_reporter(self):
        self.report()
        self.assertEqual(self.buyer.get('/marketplace/moderation/reports').status_code,403)
        with patch.dict(os.environ,{'ECOSTITCH_ADMIN_USER_IDS':'other'}):
            rows=self.other.get('/marketplace/moderation/reports').json()['items'];self.assertEqual(len(rows),1)
            self.assertNotIn('reporter_id',rows[0]);self.assertNotIn('email',str(rows))
            self.assertFalse(self.buyer.get('/marketplace/moderation/access').json()['is_admin'])
    def test_review_requires_admin_note_and_current_version(self):
        report=self.report();path='/marketplace/moderation/reports/'+report['id']+'/review'
        body={'status':'dismissed','note':'No violation found','version':1}
        self.assertEqual(self.buyer.post(path,json=body).status_code,403)
        with patch.dict(os.environ,{'ECOSTITCH_ADMIN_USER_IDS':'other'}):
            self.assertEqual(self.other.post(path,json={**body,'note':'   '}).status_code,409)
            self.assertEqual(self.other.post(path,json=body).status_code,200)
            self.assertEqual(self.other.post(path,json=body).status_code,409)
            self.assertEqual(self.other.get('/marketplace/moderation/reports?status=dismissed').json()['total'],1)
        self.assertEqual(self.buyer.get('/marketplace/listings/'+self.listing['id']).json()['status'],'published')

    def test_invalid_reason_and_private_listing_cannot_be_reported(self):
        path='/marketplace/listings/'+self.listing['id']+'/reports'
        self.assertEqual(self.buyer.post(path,json={'reason':'invalid'}).status_code,422)
        self.seller.post('/marketplace/listings/'+self.listing['id']+'/status',json={'status':'archived','version':1})
        self.assertEqual(self.buyer.post(path,json={'reason':'other'}).status_code,404)
    def test_no_admin_is_enabled_by_default(self):
        with patch.dict(os.environ,{'ECOSTITCH_ADMIN_USER_IDS':''}):
            self.assertFalse(self.other.get('/marketplace/moderation/access').json()['is_admin'])
            self.assertEqual(self.other.get('/marketplace/moderation/reports').status_code,403)
