import base64
import io
import os
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from auth_test_support import authenticated_client, confirm_garment_fixture
from app.main import app
from app.services import local_store
from app.services.mockup_provider import LocalPreviewProvider


class LocalDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='ecostitch-db-test-')
        self.environment = patch.dict(os.environ, {'ECOSTITCH_DATA_DIR': self.temporary.name})
        self.environment.start()
        self.client = authenticated_client()
        image = io.BytesIO()
        Image.new('RGBA', (30, 40), '#34536E').save(image, format='PNG')
        self.image = image.getvalue()

    def tearDown(self):
        self.client.close()
        self.environment.stop()
        self.temporary.cleanup()

    def upload(self):
        response = self.client.post('/local/garments', json={
            'image_data': base64.b64encode(self.image).decode(),
            'garment_type': 'jeans', 'size_label': 'M'})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_upload_survives_new_database_connection(self):
        garment = self.upload()
        reopened = local_store.get_garment_by_id(garment['id'])
        self.assertEqual(reopened['garment_type'], 'jeans')
        self.assertEqual(len(local_store.list_garments()), 1)
        image = self.client.get(garment['image_url'])
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image.headers['content-type'], 'image/png')
        self.assertTrue((local_store.data_dir() / 'ecostitch.sqlite3').exists())

    def test_processing_panels_preview_and_cache_are_saved(self):
        garment = self.upload()
        identifier = garment['id']
        with patch('app.routers.garments.preprocess_and_clean_garment', return_value=(self.image, False, None)):
            response = self.client.post(f'/garments/{identifier}/preprocess')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.client.get(response.json()['cutout_image_url']).status_code, 200)
        confirm_garment_fixture(self.client, garment)
        panels = self.client.post('/generate-panels', json={'garment_id':identifier})
        self.assertEqual(panels.status_code, 200)
        self.assertEqual(panels.json()['garment_type'], 'jeans')
        self.assertEqual(panels.json()['persistence_status'], 'saved')
        saved = local_store.get_garment_by_id(identifier)
        self.assertEqual(saved['computed_panels'], panels.json()['computed_panels'])
        with patch('app.routers.garments.get_mockup_provider', return_value=LocalPreviewProvider()):
            preview = self.client.post('/generate-ai-mockup', json={'garment_id':identifier})
            self.assertEqual(preview.json()['status'], 'ready', preview.text)
            self.assertEqual(self.client.get(preview.json()['mockup_url']).status_code, 200)
            cached = self.client.post('/generate-ai-mockup', json={'garment_id':identifier})
            self.assertTrue(cached.json()['cached'])
        export = self.client.post('/export-pdf', json={'garment_id':identifier, 'garment_type':'jeans', 'size_label':'M'})
        self.assertEqual(export.status_code, 200, export.text[:100])
        self.assertTrue(export.content.startswith(b'%PDF-'))
        with local_store.connection() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM mockup_pairs').fetchone()[0], 1)

    def test_invalid_upload_does_not_create_a_record(self):
        response = self.client.post('/local/garments', json={'image_data':'broken'})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get('/local/garments').json(), [])

    def test_files_cannot_escape_local_storage(self):
        for path in ('../ecostitch.sqlite3', '/etc/passwd', 'C:/Windows/win.ini', '..\\ecostitch.sqlite3'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                local_store.file_path(path)

    def test_size_charts_and_health_do_not_require_cloud(self):
        chart = self.client.get('/local/sizes/jeans')
        self.assertEqual(chart.status_code, 200)
        self.assertEqual(len(chart.json()), 6)
        self.assertEqual(chart.json()[2]['size_label'], 'M')
        self.assertEqual(self.client.get('/health').json()['database'], 'sqlite')


if __name__ == '__main__':
    unittest.main()
