import base64
import io
import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from PIL import Image
from app.main import app
from app.services import auth_service,local_store


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-market-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'SMTP_HOST':''});self.env.start()
        self.a=TestClient(app);self.b=TestClient(app)
        for identifier,name in [('seller-a','First Seller'),('seller-b','Second Seller')]:
            with local_store.connection() as db:
                db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',(identifier,identifier+'@example.test',name,None,None,local_store.now()))
        self.a.headers['Authorization']='Bearer '+auth_service.issue_session('seller-a')
        self.b.headers['Authorization']='Bearer '+auth_service.issue_session('seller-b')
        raw=io.BytesIO();Image.new('RGB',(80,100),'blue').save(raw,format='PNG')
        self.image=base64.b64encode(raw.getvalue()).decode()
        self.payload={'title':'Reworked denim tote','description':'A handmade tote from rescued denim with two sturdy handles.','category':'Bag','price_minor':150000,'status':'draft','images':[self.image]}
    def tearDown(self):
        self.a.close();self.b.close();self.env.stop();self.temp.cleanup()
    def create(self,client=None,**overrides):
        r=(client or self.a).post('/marketplace/listings',json={**self.payload,**overrides})
        self.assertEqual(r.status_code,201,r.text);return r.json()
    def test_marketplace_requires_authentication(self):
        anonymous=TestClient(app)
        self.assertEqual(anonymous.get('/marketplace/listings').status_code,401)
        self.assertEqual(anonymous.post('/marketplace/listings',json=self.payload).status_code,401)
        anonymous.close()
    def test_drafts_are_owner_only_including_photos(self):
        listing=self.create();url=listing['photos'][0]['url']
        self.assertEqual(self.a.get('/marketplace/listings').json()['total'],0)
        self.assertEqual(self.a.get('/marketplace/listings?mine=true').json()['total'],1)
        self.assertEqual(self.b.get('/marketplace/listings?mine=true').json()['total'],0)
        self.assertEqual(self.b.get('/marketplace/listings/'+listing['id']).status_code,404)
        self.assertEqual(self.a.get(url).status_code,200);self.assertEqual(self.b.get(url).status_code,404)
    def test_published_listing_and_photos_are_visible_but_private_assets_remain_private(self):
        listing=self.create(status='published')
        result=self.b.get('/marketplace/listings').json()['items'][0]
        self.assertFalse(result['is_owner']);self.assertNotIn('email',str(result));self.assertNotIn('path',str(result))
        self.assertEqual(self.b.get(result['photos'][0]['url']).status_code,200)
        with local_store.connection() as db:path=db.execute('SELECT path FROM marketplace_photos').fetchone()[0]
        self.assertEqual(self.b.get('/local/files/'+path).status_code,404)
        self.assertEqual(self.a.get('/local/files/'+path).status_code,200)
    def test_only_owner_can_edit_archive_or_restore(self):
        listing=self.create(status='published');identifier=listing['id']
        self.assertEqual(self.b.put('/marketplace/listings/'+identifier,json={**self.payload,'version':1}).status_code,404)
        self.assertEqual(self.b.post('/marketplace/listings/'+identifier+'/status',json={'version':1,'status':'archived'}).status_code,404)
        archived=self.a.post('/marketplace/listings/'+identifier+'/status',json={'version':1,'status':'archived'})
        self.assertEqual(archived.status_code,200);self.assertEqual(archived.json()['status'],'archived')
        self.assertEqual(self.b.get(listing['photos'][0]['url']).status_code,404)
        restored=self.a.post('/marketplace/listings/'+identifier+'/status',json={'version':2,'status':'draft'})
        self.assertEqual(restored.status_code,200);self.assertEqual(restored.json()['status'],'draft')
        self.assertEqual(self.a.get(listing['photos'][0]['url']).status_code,200)
    def test_publishing_requires_a_photo_and_drafts_may_have_none(self):
        draft=self.create(images=[])
        self.assertEqual(self.a.post('/marketplace/listings',json={**self.payload,'images':[],'status':'published'}).status_code,409)
        r=self.a.put('/marketplace/listings/'+draft['id'],json={**self.payload,'status':'published','version':1})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()['status'],'published')
    def test_prices_and_categories_are_validated_and_currency_is_fixed(self):
        for invalid in [{'price_minor':0},{'price_minor':-1},{'price_minor':10.5},{'category':'Other'},{'price_minor':100000001}]:
            self.assertEqual(self.a.post('/marketplace/listings',json={**self.payload,**invalid}).status_code,422)
        listing=self.create();self.assertEqual(listing['price_minor'],150000);self.assertEqual(listing['currency'],'PKR')
    def test_invalid_images_do_not_create_a_listing_or_partial_photo_set(self):
        self.assertEqual(self.a.post('/marketplace/listings',json={**self.payload,'images':[self.image,'not-an-image']}).status_code,409)
        self.assertEqual(self.a.get('/marketplace/listings?mine=true').json()['total'],0)
        self.assertEqual(self.a.post('/marketplace/listings',json={**self.payload,'images':[self.image]*5}).status_code,422)
    def test_search_category_sort_pagination_and_literal_query(self):
        self.create(title='Small denim pouch',category='Accessory',price_minor=50000,status='published')
        self.create(title='Large denim tote',price_minor=200000,status='published')
        self.create(title='Green cushion cover',description='A soft green cotton cover with an envelope closure.',category='Home',price_minor=100000,status='published')
        self.assertEqual(self.b.get('/marketplace/listings?query=denim').json()['total'],2)
        self.assertEqual(self.b.get('/marketplace/listings?category=Home').json()['total'],1)
        first=self.b.get('/marketplace/listings?sort=price_asc&page_size=1').json()
        self.assertEqual(first['items'][0]['price_minor'],50000);self.assertTrue(first['has_more'])
        self.assertEqual(self.b.get('/marketplace/listings?sort=price_desc').json()['items'][0]['price_minor'],200000)
        self.assertEqual(self.b.get('/marketplace/listings',params={'query':"' OR 1=1 --"}).json()['total'],0)
        self.assertEqual(self.b.get('/marketplace/listings?page=0').status_code,422)
    def test_stale_edits_and_archive_requests_are_rejected(self):
        listing=self.create();url='/marketplace/listings/'+listing['id']
        updated=self.a.put(url,json={**self.payload,'version':1,'images':[],'title':'Updated denim tote'})
        self.assertEqual(updated.status_code,200);self.assertEqual(updated.json()['version'],2)
        self.assertEqual(self.a.put(url,json={**self.payload,'version':1}).status_code,409)
        self.assertEqual(self.a.post(url+'/status',json={'version':1,'status':'archived'}).status_code,409)
    def test_seller_profile_exposes_only_public_name_and_published_collection(self):
        self.create(status='published');self.create(title='Private draft tote')
        response=self.b.get('/marketplace/sellers/seller-a').json()
        self.assertEqual(response,{'id':'seller-a','name':'First Seller','published_listings':1})
        self.assertEqual(self.b.get('/marketplace/listings?seller=seller-a').json()['total'],1)
        self.assertEqual(self.b.get('/marketplace/sellers/seller-b').status_code,404)
    def test_listing_edits_do_not_duplicate_photos_when_none_are_selected(self):
        listing=self.create();r=self.a.put('/marketplace/listings/'+listing['id'],json={**self.payload,'images':[],'version':1})
        self.assertEqual(r.json()['photos'],listing['photos'])
    def test_normalized_photos_are_jpeg_and_persist_after_new_connection(self):
        listing=self.create();photo=self.a.get(listing['photos'][0]['url'])
        self.assertEqual(photo.headers['content-type'],'image/jpeg')
        image=Image.open(io.BytesIO(photo.content));self.assertEqual(image.format,'JPEG')
        response=self.a.get('/marketplace/listings/'+listing['id'])
        self.assertEqual(response.json()['title'],listing['title'])

if __name__=='__main__':unittest.main()
