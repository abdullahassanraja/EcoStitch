import base64
import io
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from PIL import Image
from app.main import app
from app.services import auth_service,local_store,orders


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-orders-');self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'SMTP_HOST':''});self.env.start()
        self.seller=TestClient(app);self.buyer=TestClient(app);self.other=TestClient(app)
        for identifier,client in [('seller',self.seller),('buyer',self.buyer),('other',self.other)]:
            with local_store.connection() as db:db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',(identifier,identifier+'@example.test',identifier.title(),None,None,local_store.now()))
            client.headers['Authorization']='Bearer '+auth_service.issue_session(identifier)
        image=io.BytesIO();Image.new('RGB',(30,40),'blue').save(image,format='PNG');self.image=base64.b64encode(image.getvalue()).decode()
        self.listing_payload={'title':'Upcycled denim tote','description':'A reusable handmade bag with denim handles.','category':'Bag','price_minor':150050,'available_stock':2,'delivery_fee_minor':20000,'status':'published','images':[self.image]}
        r=self.seller.post('/marketplace/listings',json=self.listing_payload);self.assertEqual(r.status_code,201,r.text);self.listing=r.json()
        self.delivery={'full_name':'Test Buyer','phone':'03001234567','address':'123 Test Street, Block A','city':'Islamabad','postal_code':'44000','country':'Pakistan'}
    def tearDown(self):
        self.seller.close();self.buyer.close();self.other.close();self.env.stop();self.temp.cleanup()
    def payload(self,**changes):
        return {'listing_id':self.listing['id'],'listing_version':self.listing['version'],'quantity':1,'idempotency_key':str(uuid4()),'delivery':self.delivery,**changes}
    def place(self,client=None,**changes):
        r=(client or self.buyer).post('/marketplace/orders',json=self.payload(**changes));self.assertEqual(r.status_code,201,r.text);return r.json()
    def action(self,order,action,client=None,**extra):
        r=(client or self.seller).post('/marketplace/orders/'+order['id']+'/status',json={'action':action,'version':order['version'],**extra});self.assertEqual(r.status_code,200,r.text);return r.json()
    def test_checkout_reserves_stock_and_snapshots_exact_total(self):
        order=self.place(quantity=2)
        self.assertEqual(order['unit_price_minor'],150050);self.assertEqual(order['delivery_fee_minor'],20000);self.assertEqual(order['total_minor'],320100)
        self.assertEqual(order['payment_status'],'due_on_delivery');self.assertEqual(order['status'],'pending')
        self.assertEqual(self.seller.get('/marketplace/listings/'+self.listing['id']).json()['available_stock'],0)
    def test_duplicate_checkout_is_idempotent_even_after_stock_changes(self):
        payload=self.payload();first=self.buyer.post('/marketplace/orders',json=payload);again=self.buyer.post('/marketplace/orders',json=payload)
        self.assertEqual(first.json()['id'],again.json()['id'])
        self.assertEqual(self.seller.get('/marketplace/listings/'+self.listing['id']).json()['available_stock'],1)
        changed=self.buyer.post('/marketplace/orders',json={**payload,'quantity':2});self.assertEqual(changed.status_code,409)
    def test_two_buyers_cannot_oversell_the_last_item(self):
        with local_store.connection() as db:db.execute('UPDATE marketplace_listings SET available_stock=1 WHERE id=?',(self.listing['id'],))
        data=self.payload();other={**data,'idempotency_key':str(uuid4())}
        def purchase(actor,payload):
            token=auth_service.actor.set(actor)
            try:return orders.create(payload)
            except ValueError:return None
            finally:auth_service.actor.reset(token)
        with ThreadPoolExecutor(max_workers=2) as pool:
            a=pool.submit(purchase,'buyer',data);b=pool.submit(purchase,'other',other);results=[a.result(),b.result()]
        self.assertEqual(sum(value is not None for value in results),1)
        with local_store.connection() as db:self.assertEqual(db.execute('SELECT available_stock FROM marketplace_listings WHERE id=?',(self.listing['id'],)).fetchone()[0],0)
    def test_price_changes_require_reconfirmation_and_existing_order_keeps_snapshot(self):
        old_payload=self.payload();order=self.place()
        current=self.seller.get('/marketplace/listings/'+self.listing['id']).json()
        response=self.seller.put('/marketplace/listings/'+self.listing['id'],json={**self.listing_payload,'images':[],'version':current['version'],'price_minor':200000,'available_stock':current['available_stock']})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.other.post('/marketplace/orders',json=old_payload).status_code,409)
        saved=self.buyer.get('/marketplace/orders/'+order['id']).json();self.assertEqual(saved['unit_price_minor'],150050);self.assertEqual(saved['total_minor'],170050)
    def test_self_order_drafts_zero_stock_and_invalid_delivery_are_rejected(self):
        self.assertEqual(self.seller.post('/marketplace/orders',json=self.payload()).status_code,409)
        for change in [{'quantity':0},{'quantity':1.5},{'delivery':{**self.delivery,'address':' '}},{'delivery':{**self.delivery,'phone':'abc'}},{'delivery':{**self.delivery,'country':'Other'}}]:
            self.assertEqual(self.buyer.post('/marketplace/orders',json=self.payload(**change)).status_code,422)
        self.seller.post('/marketplace/listings/'+self.listing['id']+'/status',json={'version':1,'status':'archived'})
        self.assertEqual(self.buyer.post('/marketplace/orders',json=self.payload()).status_code,404)
    def test_addresses_and_order_photos_are_only_available_to_participants(self):
        order=self.place();path='/marketplace/orders/'+order['id']
        self.assertEqual(self.other.get(path).status_code,404);self.assertEqual(self.other.get(path+'/photo').status_code,404)
        self.assertEqual(self.seller.get(path).json()['delivery'],self.delivery)
        self.assertEqual(self.buyer.get(path+'/photo').status_code,200)
        self.assertEqual(self.other.get('/marketplace/orders').json()['total'],0)
        self.assertEqual(self.seller.get('/marketplace/orders?view=sales').json()['total'],1)
        public=self.other.get('/marketplace/listings').text
        self.assertNotIn(self.delivery['phone'],public);self.assertNotIn(self.delivery['address'],public)
    def test_buyer_cancellation_releases_stock_once_and_rejects_replay(self):
        order=self.place();cancelled=self.action(order,'cancel',self.buyer)
        self.assertEqual(cancelled['status'],'cancelled');self.assertEqual(cancelled['payment_status'],'not_due')
        self.assertEqual(self.seller.get('/marketplace/listings/'+self.listing['id']).json()['available_stock'],2)
        replay=self.buyer.post('/marketplace/orders/'+order['id']+'/status',json={'version':order['version'],'action':'cancel'})
        self.assertEqual(replay.status_code,409)
        repeat=self.buyer.post('/marketplace/orders/'+order['id']+'/status',json={'version':cancelled['version'],'action':'cancel'})
        self.assertEqual(repeat.status_code,409)
        self.assertEqual(self.seller.get('/marketplace/listings/'+self.listing['id']).json()['available_stock'],2)
    def test_seller_rejection_releases_stock(self):
        rejected=self.action(self.place(),'reject');self.assertEqual(rejected['status'],'rejected')
        self.assertEqual(self.seller.get('/marketplace/listings/'+self.listing['id']).json()['available_stock'],2)
    def test_fulfilment_transitions_require_correct_actor_and_cod_confirmation(self):
        pending=self.place();path='/marketplace/orders/'+pending['id']+'/status'
        self.assertEqual(self.buyer.post(path,json={'version':1,'action':'confirm'}).status_code,409)
        self.assertEqual(self.other.post(path,json={'version':1,'action':'cancel'}).status_code,404)
        confirmed=self.action(pending,'confirm');dispatched=self.action(confirmed,'dispatch',carrier='Test courier',tracking_reference='REF-123')
        self.assertEqual(dispatched['tracking'],{'carrier':'Test courier','reference':'REF-123'})
        self.assertEqual(self.buyer.post(path,json={'version':dispatched['version'],'action':'cancel'}).status_code,409)
        self.assertEqual(self.seller.post(path,json={'version':dispatched['version'],'action':'deliver'}).status_code,409)
        delivered=self.action(dispatched,'deliver',cod_collected=True)
        self.assertEqual(delivered['status'],'delivered');self.assertEqual(delivered['payment_status'],'seller_reported_collected');self.assertEqual(len(delivered['events']),4)
    def test_order_photo_survives_listing_archive_and_replacement(self):
        order=self.place();current=self.seller.get('/marketplace/listings/'+self.listing['id']).json()
        self.seller.put('/marketplace/listings/'+self.listing['id'],json={**self.listing_payload,'title':'A different listing title','version':current['version'],'available_stock':current['available_stock']})
        saved=self.buyer.get('/marketplace/orders/'+order['id']).json();self.assertEqual(saved['product']['title'],self.listing['title'])
        self.assertEqual(self.buyer.get(saved['product']['photo_url']).status_code,200)
    def test_legacy_listing_edits_do_not_reset_reserved_stock(self):
        self.place();current=self.seller.get('/marketplace/listings/'+self.listing['id']).json()
        legacy={key:value for key,value in self.listing_payload.items() if key not in ('available_stock','delivery_fee_minor')};legacy.update(version=current['version'],images=[])
        response=self.seller.put('/marketplace/listings/'+self.listing['id'],json=legacy)
        self.assertEqual(response.json()['available_stock'],1);self.assertEqual(response.json()['delivery_fee_minor'],20000)
    def test_order_filters_and_pagination_do_not_mix_sales_and_purchases(self):
        self.place()
        self.assertEqual(self.buyer.get('/marketplace/orders?view=sales').json()['total'],0)
        self.assertEqual(self.buyer.get('/marketplace/orders?status=confirmed').json()['total'],0)
        self.assertEqual(self.buyer.get('/marketplace/orders?page=0').status_code,422)
        self.assertEqual(self.buyer.get('/marketplace/orders?page_size=100').status_code,422)

    def test_order_summary_is_private_and_tracks_awaiting_seller_confirmation(self):
        order=self.place()
        self.assertEqual(self.seller.get('/marketplace/order-summary').json(),{'purchases':0,'sales':1,'pending_sales':1})
        self.assertEqual(self.buyer.get('/marketplace/order-summary').json(),{'purchases':1,'sales':0,'pending_sales':0})
        self.assertEqual(self.other.get('/marketplace/order-summary').json(),{'purchases':0,'sales':0,'pending_sales':0})
        self.action(order,'confirm')
        self.assertEqual(self.seller.get('/marketplace/order-summary').json()['pending_sales'],0)

if __name__=='__main__':unittest.main()
