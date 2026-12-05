import os
import unittest
from unittest.mock import patch
from uuid import uuid4
import test_orders


class ListingVisibilityTests(unittest.TestCase):
    setUp=test_orders.OrderTests.setUp
    tearDown=test_orders.OrderTests.tearDown

    def change(self,hidden=True,version=None):
        current=self.seller.get('/marketplace/listings/'+self.listing['id']).json()
        with patch.dict(os.environ,{'ECOSTITCH_ADMIN_USER_IDS':'other'}):
            return self.other.post('/marketplace/moderation/listings/'+self.listing['id']+'/visibility',json={'hidden':hidden,'note':'Reviewed listing content','version':version or current['version']})

    def test_hidden_listing_leaves_discovery_and_blocks_detail_photo_checkout(self):
        self.assertEqual(self.change().status_code,200)
        path='/marketplace/listings/'+self.listing['id']
        self.assertEqual(self.buyer.get('/marketplace/listings').json()['total'],0)
        self.assertEqual(self.buyer.get(path).status_code,404)
        self.assertEqual(self.buyer.get(self.listing['photos'][0]['url']).status_code,404)
        self.assertEqual(self.buyer.get('/marketplace/sellers/seller').status_code,404)
        payload={'listing_id':self.listing['id'],'listing_version':2,'quantity':1,'idempotency_key':str(uuid4()),'delivery':self.delivery}
        self.assertEqual(self.buyer.post('/marketplace/orders',json=payload).status_code,404)

    def test_owner_sees_reason_but_cannot_republish_or_clear_hidden_flag(self):
        self.change();current=self.seller.get('/marketplace/listings/'+self.listing['id']).json()
        self.assertTrue(current['moderation_hidden']);self.assertEqual(current['moderation_reason'],'Reviewed listing content')
        payload={**self.listing_payload,'images':[],'version':current['version']}
        self.assertEqual(self.seller.put('/marketplace/listings/'+self.listing['id'],json=payload).status_code,409)
        result=self.seller.put('/marketplace/listings/'+self.listing['id'],json={**payload,'status':'draft'})
        self.assertEqual(result.status_code,200);self.assertTrue(result.json()['moderation_hidden'])

    def test_restore_returns_private_draft_with_audited_history_and_version(self):
        self.change();self.assertEqual(self.change(False,version=1).status_code,409)
        restored=self.change(False);self.assertEqual(restored.status_code,200)
        self.assertFalse(restored.json()['moderation_hidden']);self.assertEqual(restored.json()['status'],'draft')
        self.assertEqual([x['action'] for x in restored.json()['moderation_events']],['hide','restore_to_draft'])
        self.assertEqual(self.buyer.get('/marketplace/listings').json()['total'],0)
        result=self.seller.put('/marketplace/listings/'+self.listing['id'],json={**self.listing_payload,'images':[],'version':restored.json()['version']})
        self.assertEqual(result.status_code,200)
        public=self.buyer.get('/marketplace/listings/'+self.listing['id']).json()
        self.assertNotIn('moderation_reason',public)

    def test_admin_permission_reason_and_hidden_queue(self):
        path='/marketplace/moderation/listings/'+self.listing['id']
        self.assertEqual(self.buyer.get(path).status_code,403)
        self.assertEqual(self.seller.post(path+'/visibility',json={'hidden':True,'note':'A test reason','version':1}).status_code,403)
        with patch.dict(os.environ,{'ECOSTITCH_ADMIN_USER_IDS':'other'}):
            self.assertEqual(self.other.post(path+'/visibility',json={'hidden':True,'note':'     ','version':1}).status_code,409)
        self.change()
        with patch.dict(os.environ,{'ECOSTITCH_ADMIN_USER_IDS':'other'}):
            result=self.other.get('/marketplace/moderation/listings?hidden=true').json()
            self.assertEqual(result['total'],1);self.assertEqual(result['items'][0]['id'],self.listing['id'])
            self.assertEqual(self.other.get(self.listing['photos'][0]['url']).status_code,200)

    def test_existing_order_and_photo_survive_hide_and_stock_can_be_returned(self):
        payload={'listing_id':self.listing['id'],'listing_version':1,'quantity':1,'idempotency_key':str(uuid4()),'delivery':self.delivery}
        order=self.buyer.post('/marketplace/orders',json=payload).json();self.change()
        path='/marketplace/orders/'+order['id']
        self.assertEqual(self.buyer.get(path).status_code,200)
        self.assertEqual(self.buyer.get(path+'/photo').status_code,200)
        self.assertEqual(self.other.get(path).status_code,404)
        self.assertEqual(self.buyer.post(path+'/status',json={'action':'cancel','version':1}).status_code,200)
        listing=self.seller.get('/marketplace/listings/'+self.listing['id']).json()
        self.assertEqual(listing['available_stock'],2);self.assertTrue(listing['moderation_hidden'])
