import io
import os
import tempfile
import time
import unittest
from unittest.mock import patch,Mock
from fastapi.testclient import TestClient
from app.main import app
from app.services import auth_service as auth,local_store,account_mail


class AccountManagementTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ecostitch-accounts-')
        self.env=patch.dict(os.environ,{'ECOSTITCH_DATA_DIR':self.temp.name,'SMTP_HOST':'','GOOGLE_CLIENT_ID':'test.apps.googleusercontent.com','GOOGLE_CLIENT_SECRET':'fixture'});self.env.start()
        self.a=TestClient(app);self.b=TestClient(app)
        response=self.a.post('/auth/register',json={'email':'maker@example.test','password':'original-password-12','name':'Original Maker'})
        self.assertEqual(response.status_code,201,response.text);self.user=response.json()['user']
    def tearDown(self):
        self.a.close();self.b.close();self.env.stop();self.temp.cleanup()
    def test_profile_preferences_are_private_persistent_and_validated(self):
        r=self.a.put('/auth/profile',json={'name':'Full Maker Name','preferences':{'units':'in','fabric_reserve':20},'user_id':'another-user'})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.a.get('/auth/me').json()['user']['preferences'],{'units':'in','fabric_reserve':20})
        self.assertEqual(self.a.get('/auth/me').json()['user']['name'],'Full Maker Name')
        self.assertEqual(self.b.put('/auth/profile',json={'name':'Wrong Person'}).status_code,401)
        self.assertEqual(self.a.put('/auth/profile',json={'name':'Valid Name','preferences':{'units':'meters','fabric_reserve':999}}).status_code,422)
    def test_google_requires_name_confirmation_once_and_keeps_same_identity(self):
        with patch('google.oauth2.id_token.verify_oauth2_token',return_value={'sub':'google-user','email':'google@example.test','name':'Provider Name','email_verified':True}):
            result=self.b.post('/auth/google/token',json={'id_token':'x'*40})
        self.assertEqual(result.status_code,200,result.text)
        user=result.json()['user'];self.assertFalse(user['profile_complete']);self.assertTrue(user['email_verified'])
        self.assertEqual(self.b.get('/local/garments').status_code,403)
        self.assertEqual(self.b.put('/auth/profile',json={'name':'   '}).status_code,422)
        confirmed=self.b.put('/auth/profile',json={'name':'Confirmed Full Name'})
        self.assertTrue(confirmed.json()['user']['profile_complete'])
        self.assertEqual(confirmed.json()['user']['id'],user['id'])
        self.assertEqual(self.b.get('/local/garments').status_code,200)
        with patch('google.oauth2.id_token.verify_oauth2_token',return_value={'sub':'google-user','email':'google@example.test','name':'Provider Name','email_verified':True}):
            again=self.b.post('/auth/google/token',json={'id_token':'x'*40})
        self.assertEqual(again.json()['user']['name'],'Confirmed Full Name')
        self.assertTrue(again.json()['user']['profile_complete'])
    def test_password_change_requires_current_password_and_revokes_other_sessions(self):
        self.b.post('/auth/login',json={'email':self.user['email'],'password':'original-password-12'})
        self.assertEqual(self.a.post('/auth/change-password',json={'current_password':'incorrect','new_password':'new-password-123'}).status_code,422)
        self.assertEqual(self.b.get('/auth/me').status_code,200)
        r=self.a.post('/auth/change-password',json={'current_password':'original-password-12','new_password':'new-password-123'})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.a.get('/auth/me').status_code,200)
        self.assertEqual(self.b.get('/auth/me').status_code,401)
        self.assertEqual(self.b.post('/auth/login',json={'email':self.user['email'],'password':'original-password-12'}).status_code,401)
        self.assertEqual(self.b.post('/auth/login',json={'email':self.user['email'],'password':'new-password-123'}).status_code,200)
    def test_verification_tokens_are_hashed_single_use_expiring_and_purpose_bound(self):
        token=auth.create_account_token(self.user['id'],'verify')
        with local_store.connection() as db:self.assertNotEqual(db.execute('SELECT token_hash FROM account_tokens').fetchone()[0],token)
        self.assertEqual(self.a.post('/auth/reset-password',json={'token':token,'new_password':'new-password-123'}).status_code,422)
        self.assertEqual(self.a.post('/auth/verify-email',json={'token':token}).status_code,200)
        self.assertTrue(self.a.get('/auth/me').json()['user']['email_verified'])
        self.assertEqual(self.a.post('/auth/verify-email',json={'token':token}).status_code,422)
        expired=auth.create_account_token(self.user['id'],'verify')
        with local_store.connection() as db:db.execute('UPDATE account_tokens SET expires_at=0')
        self.assertEqual(self.a.post('/auth/verify-email',json={'token':expired}).status_code,422)
    def test_password_reset_revokes_sessions_and_can_only_be_used_once(self):
        token=auth.create_account_token(self.user['id'],'reset')
        response=self.b.post('/auth/reset-password',json={'token':token,'new_password':'recovered-password-123'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.a.get('/auth/me').status_code,401)
        self.assertEqual(self.b.post('/auth/reset-password',json={'token':token,'new_password':'another-password-123'}).status_code,422)
        self.assertEqual(self.b.post('/auth/login',json={'email':self.user['email'],'password':'recovered-password-123'}).status_code,200)
    def test_forgot_password_does_not_expose_account_existence_or_tokens(self):
        with patch('app.services.account_mail.configured',return_value=True),patch('app.services.account_mail.send_account_link',return_value='sent') as send:
            found=self.b.post('/auth/forgot-password',json={'email':self.user['email']})
            missing=self.b.post('/auth/forgot-password',json={'email':'missing@example.test'})
        self.assertEqual(found.json(),missing.json());self.assertEqual(found.status_code,200);send.assert_called_once()
        self.assertNotIn('token',found.text)
    def test_unconfigured_mail_fails_honestly_without_issuing_recovery_secrets(self):
        self.assertEqual(self.a.post('/auth/send-verification',json={}).status_code,503)
        self.assertEqual(self.b.post('/auth/forgot-password',json={'email':self.user['email']}).status_code,503)
    def test_smtp_uses_starttls_and_never_returns_the_email_token(self):
        smtp=Mock();smtp.__enter__=Mock(return_value=smtp);smtp.__exit__=Mock(return_value=False)
        settings={'SMTP_HOST':'smtp.gmail.com','SMTP_PORT':'587','SMTP_USERNAME':'sender@example.test','SMTP_PASSWORD':'test-app-password','SMTP_FROM_EMAIL':'sender@example.test'}
        with patch.dict(os.environ,settings),patch('app.services.account_mail.smtplib.SMTP',return_value=smtp):
            result=self.a.post('/auth/send-verification',json={})
        self.assertEqual(result.status_code,200,result.text);smtp.starttls.assert_called_once();smtp.login.assert_called_once()
        message=smtp.send_message.call_args.args[0]
        self.assertIn('/#verify-email=',message.get_content());self.assertEqual(message['To'],self.user['email'])
        self.assertNotIn('verify-email=',result.text)
    def test_failed_smtp_does_not_leave_a_usable_new_token(self):
        settings={'SMTP_HOST':'smtp.gmail.com','SMTP_USERNAME':'sender@example.test','SMTP_PASSWORD':'test-app-password','SMTP_FROM_EMAIL':'sender@example.test'}
        with patch.dict(os.environ,settings),patch('app.services.account_mail.smtplib.SMTP',side_effect=OSError('offline')):
            self.assertEqual(account_mail.send_account_link(self.user,'verify'),'failed')
        with local_store.connection() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM account_tokens').fetchone()[0],0)

if __name__=='__main__':unittest.main()
