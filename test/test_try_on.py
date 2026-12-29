import base64
import io
import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from PIL import Image
from app.main import app
from app.services import auth_service, local_store


class TryOnTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ecostitch-try-on-')
        self.env = patch.dict(os.environ, {'ECOSTITCH_DATA_DIR': self.temp.name,'ECOSTITCH_TRY_ON_DIR':self.temp.name+'/private'})
        self.env.start()
        self.a, self.b = TestClient(app), TestClient(app)
        for identifier, client in [('a', self.a), ('b', self.b)]:
            with local_store.connection() as db:
                db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',
                           (identifier, identifier+'@example.test', 'Test User', None, None, local_store.now()))
            client.headers['Authorization'] = 'Bearer '+auth_service.issue_session(identifier)
        raw = io.BytesIO()
        Image.new('RGB', (80, 100), 'blue').save(raw, format='PNG')
        self.payload = {'person_image': base64.b64encode(raw.getvalue()).decode(),
                        'product_image': base64.b64encode(raw.getvalue()).decode(), 'category': 'tops'}

    def tearDown(self):
        self.a.close()
        self.b.close()
        self.env.stop()
        self.temp.cleanup()

    def test_authentication_and_truthful_capabilities(self):
        anonymous = TestClient(app)
        try:
            self.assertEqual(anonymous.get('/try-on/capabilities').status_code, 401)
            self.assertEqual(anonymous.post('/try-on/inputs', json=self.payload).status_code, 401)
        finally:
            anonymous.close()
        with patch('app.services.try_on_jobs.available',return_value=False):
            info = self.a.get('/try-on/capabilities').json()
        self.assertFalse(info['generation_available'])
        self.assertEqual(info['avatars'], [])

    def test_preparation_photos_and_deletion_are_owner_only(self):
        response = self.a.post('/try-on/inputs', json=self.payload)
        self.assertEqual(response.status_code, 201, response.text)
        item = response.json()
        for key in ('person_url', 'product_url'):
            self.assertEqual(self.a.get(item[key]).status_code, 200)
            self.assertIn('no-store',self.a.get(item[key]).headers['cache-control'])
            self.assertEqual(self.b.get(item[key]).status_code, 404)
        url = '/try-on/inputs/'+item['id']
        self.assertEqual(self.b.delete(url).status_code, 404)
        with local_store.connection() as db:
            import json
            paths = json.loads(db.execute('SELECT paths FROM try_on_inputs').fetchone()[0])
        for path in paths:
            self.assertEqual(self.b.get('/local/files/'+path).status_code, 404)
        self.assertEqual(self.a.delete(url).status_code, 200)
        self.assertTrue(all(not local_store.file_path(p).exists() for p in paths))
        self.assertEqual(self.a.get(item['person_url']).status_code, 404)

    def test_invalid_product_does_not_leave_person_file(self):
        response = self.a.post('/try-on/inputs', json={**self.payload, 'product_image': 'invalid'})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(list(local_store.data_dir().glob('files/try-on/**/*.jpg')), [])
        self.assertEqual(self.a.post('/try-on/inputs', json={**self.payload, 'category': 'cushion'}).status_code, 422)

    def test_per_account_preparation_limit(self):
        for _ in range(20):
            self.assertEqual(self.a.post('/try-on/inputs', json=self.payload).status_code, 201)
        self.assertEqual(self.a.post('/try-on/inputs', json=self.payload).status_code, 409)
        self.assertEqual(self.b.post('/try-on/inputs', json=self.payload).status_code, 201)
