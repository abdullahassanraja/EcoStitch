import base64
import io
import json
import os
import tempfile
import time
import unittest
from urllib.parse import urlparse,parse_qs
from unittest.mock import patch,Mock
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app
from app.services import local_store,auth_service
from auth_test_support import confirm_garment_fixture


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-auth-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'GOOGLE_CLIENT_ID':'test.apps.googleusercontent.com','GOOGLE_CLIENT_SECRET':'fixture-secret','SMTP_HOST':''});self.env.start()
        self.a=TestClient(app);self.b=TestClient(app)
    def tearDown(self):
        self.a.close();self.b.close();self.env.stop();self.temp.cleanup()
    def signup(self,client,email):
        r=client.post('/auth/register',json={'email':email,'password':'A-real-test-password-74','name':'Maker'})
        self.assertEqual(r.status_code,201,r.text);return r.json()['user']
    def upload(self,client):
        image=io.BytesIO();Image.new('RGB',(30,50),'blue').save(image,format='PNG')
        r=client.post('/local/garments',json={'image_data':base64.b64encode(image.getvalue()).decode(),'garment_type':'jeans','size_label':'M'})
        self.assertEqual(r.status_code,201,r.text)
        confirm_garment_fixture(client,r.json())
        return r.json()

    def test_anonymous_cannot_read_or_process_any_project(self):
        for path in ['/local/garments','/local/green-meter','/local/files/originals/a.png','/local/sizes/jeans']:
            self.assertEqual(self.a.get(path).status_code,401)
        for path in ['/generate-panels','/generate-ai-mockup','/export-pdf']:
            self.assertEqual(self.a.post(path,json={}).status_code,401)

    def test_signup_cookie_password_hash_login_and_logout(self):
        user=self.signup(self.a,'MAKER@example.test')
        self.assertEqual(user['email'],'maker@example.test')
        self.assertEqual(self.a.get('/auth/me').json()['user']['id'],user['id'])
        with local_store.connection() as db:
            row=db.execute('SELECT * FROM users').fetchone();session=db.execute('SELECT * FROM sessions').fetchone()
        self.assertNotEqual(row['password_hash'],'A-real-test-password-74')
        self.assertNotEqual(session['token_hash'],self.a.cookies.get(auth_service.COOKIE))
        cookie_header=self.a.post('/auth/login',json={'email':user['email'],'password':'A-real-test-password-74'}).headers['set-cookie']
        self.assertIn('HttpOnly',cookie_header);self.assertIn('SameSite=lax',cookie_header)
        token=self.a.cookies.get(auth_service.COOKIE)
        self.a.post('/auth/logout',json={})
        self.assertEqual(self.a.get('/auth/me').status_code,401)
        self.assertIsNone(auth_service.session_user(token))
        self.assertEqual(self.a.post('/auth/login',json={'email':user['email'],'password':'wrong-password'}).status_code,401)
        self.assertEqual(self.a.post('/auth/login',json={'email':user['email'],'password':'A-real-test-password-74'}).status_code,200)

    def test_account_isolation_for_projects_assets_exports_and_green_meter(self):
        a=self.signup(self.a,'a@example.test');self.signup(self.b,'b@example.test')
        garment=self.upload(self.a);identifier=garment['id']
        self.assertEqual(garment['user_id'],a['id'])
        self.assertEqual(len(self.a.get('/local/garments').json()),1)
        self.assertEqual(self.b.get('/local/garments').json(),[])
        self.assertEqual(self.b.get(garment['image_url']).status_code,404)
        self.assertEqual(self.a.get(garment['image_url']).status_code,200)
        self.a.post('/generate-panels',json={'garment_id':identifier})
        candidates=self.a.get(f'/local/garments/{identifier}/recommendations').json()['candidates']
        self.assertTrue(candidates)
        self.a.post(f'/local/garments/{identifier}/selection',json={'product_id':candidates[0]['id']})
        self.a.put(f'/local/garments/{identifier}/completion',json={})
        self.assertEqual(self.a.get('/local/green-meter').json()['completed_upcycles'],1)
        self.assertEqual(self.b.get('/local/green-meter').json()['completed_upcycles'],0)
        for suffix in ['', '/recommendations','/product-blueprint','/product-pattern.pdf']:
            self.assertEqual(self.b.get('/local/garments/'+identifier+suffix).status_code,404)
        for route in ['/generate-panels','/generate-ai-mockup','/export-pdf']:
            self.assertEqual(self.b.post(route,json={'garment_id':identifier}).status_code,404)
        self.assertEqual(self.b.put(f'/local/garments/{identifier}/completion',json={}).status_code,404)
        self.assertEqual(self.b.delete(f'/local/garments/{identifier}/completion').status_code,404)

    def test_expired_session_and_origin_checks(self):
        self.signup(self.a,'a@example.test')
        self.assertEqual(self.a.post('/auth/logout',json={},headers={'Origin':'https://evil.invalid'}).status_code,403)
        with local_store.connection() as db:db.execute('UPDATE sessions SET expires_at=0')
        self.assertEqual(self.a.get('/local/garments').status_code,401)

    def test_registration_validation_and_duplicate_email(self):
        self.assertEqual(self.a.post('/auth/register',json={'email':'bad','password':'short'}).status_code,422)
        self.signup(self.a,'a@example.test')
        self.assertEqual(self.b.post('/auth/register',json={'email':'A@example.test','password':'long-enough-password'}).status_code,422)
        self.assertEqual(self.b.get('/auth/me').status_code,401)

    def test_legacy_import_is_explicit_first_account_only_and_keeps_history(self):
        image=io.BytesIO();Image.new('RGB',(10,10),'green').save(image,format='PNG')
        old=local_store.create_garment(image.getvalue(),'jeans','M')
        self.signup(self.a,'first@example.test');self.signup(self.b,'second@example.test')
        self.assertEqual(self.a.get('/local/garments').json(),[])
        self.assertEqual(self.a.get('/auth/me').json()['legacy_projects_available'],1)
        self.assertEqual(self.b.post('/auth/import-local-projects',json={}).status_code,403)
        self.assertEqual(self.a.post('/auth/import-local-projects',json={}).json()['imported'],1)
        self.assertEqual(self.a.get('/local/garments/'+old['id']).status_code,200)
        self.assertEqual(self.a.get('/local/files/'+old['image_url']).status_code,200)
        self.assertEqual(self.a.post('/auth/import-local-projects',json={}).json()['imported'],0)

    def test_google_state_binding_pkce_and_invalid_callback(self):
        r=self.a.get('/auth/google/start',follow_redirects=False)
        self.assertEqual(r.status_code,302)
        query=parse_qs(urlparse(r.headers['location']).query)
        self.assertEqual(query['code_challenge_method'],['S256'])
        self.assertEqual(query['scope'],['openid email profile'])
        state=query['state'][0]
        invalid=self.b.get('/auth/google/callback',params={'state':state,'code':'wrong'},follow_redirects=False)
        self.assertIn('invalid_state',invalid.headers['location'])
        cancelled=self.a.get('/auth/google/callback',params={'state':state,'error':'access_denied'},follow_redirects=False)
        self.assertIn('google_cancelled',cancelled.headers['location'])
        replay=self.a.get('/auth/google/callback',params={'state':state,'code':'wrong'},follow_redirects=False)
        self.assertIn('invalid_state',replay.headers['location'])

    def test_google_verified_identity_creates_session(self):
        start=self.a.get('/auth/google/start',follow_redirects=False)
        state=parse_qs(urlparse(start.headers['location']).query)['state'][0]
        token_response=Mock();token_response.json.return_value={'id_token':'provider-signed-token'}
        mock_http=Mock();mock_http.__enter__=Mock(return_value=mock_http);mock_http.__exit__=Mock(return_value=False);mock_http.post.return_value=token_response
        with patch('app.routers.auth.httpx.Client',return_value=mock_http),patch('google.oauth2.id_token.verify_oauth2_token',return_value={'sub':'verified-google-user','email':'google@example.test','email_verified':True,'name':'Google Maker'}):
            response=self.a.get('/auth/google/callback',params={'state':state,'code':'single-use-code'},follow_redirects=False)
        self.assertEqual(response.status_code,302)
        self.assertIn('signed_in=1',response.headers['location'])
        self.assertEqual(self.a.get('/auth/me').json()['user']['email'],'google@example.test')

    def test_cors_is_present_on_unauthenticated_errors(self):
        response=self.a.get('/local/garments',headers={'Origin':'http://127.0.0.1:8080'})
        self.assertEqual(response.status_code,401)
        self.assertEqual(response.headers['access-control-allow-origin'],'http://127.0.0.1:8080')
        self.assertEqual(response.headers['access-control-allow-credentials'],'true')

    def test_native_login_returns_a_revocable_bearer_session(self):
        self.signup(self.a,'native@example.test')
        response=self.b.post('/auth/login',json={'email':'native@example.test','password':'A-real-test-password-74'},headers={'X-EcoStitch-Client':'native'})
        self.assertEqual(response.status_code,200)
        token=response.json()['session_token'];self.b.cookies.clear()
        self.assertEqual(self.b.get('/local/garments',headers={'Authorization':'Bearer '+token}).status_code,200)
        self.b.post('/auth/logout',json={},headers={'Authorization':'Bearer '+token})
        self.assertEqual(self.b.get('/local/garments',headers={'Authorization':'Bearer '+token}).status_code,401)

    def test_native_google_identity_is_verified_before_session_creation(self):
        headers={'X-EcoStitch-Client':'native'}
        with patch('google.oauth2.id_token.verify_oauth2_token',side_effect=ValueError('wrong audience')):
            self.assertEqual(self.a.post('/auth/google/token',json={'id_token':'x'*30},headers=headers).status_code,401)
        with patch('google.oauth2.id_token.verify_oauth2_token',return_value={'sub':'native-google','email':'native-google@example.test','email_verified':True}):
            response=self.a.post('/auth/google/token',json={'id_token':'x'*30},headers=headers)
        self.assertEqual(response.status_code,200)
        self.assertIn('session_token',response.json())
        self.assertEqual(self.a.get('/auth/me').json()['user']['email'],'native-google@example.test')

    def test_google_does_not_silently_link_an_existing_password_account(self):
        self.signup(self.a,'same@example.test')
        with patch('google.oauth2.id_token.verify_oauth2_token',return_value={'sub':'other-provider-user','email':'same@example.test','email_verified':True}):
            response=self.b.post('/auth/google/token',json={'id_token':'x'*30})
        self.assertEqual(response.status_code,409)
        self.assertEqual(self.b.get('/auth/me').status_code,401)

    def test_login_rate_limit(self):
        for _ in range(12):self.a.post('/auth/login',json={'email':'missing@example.test','password':'wrong-password'})
        self.assertEqual(self.a.post('/auth/login',json={'email':'missing@example.test','password':'wrong-password'}).status_code,429)


if __name__=='__main__':unittest.main()
