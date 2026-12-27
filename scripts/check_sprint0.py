"""Check two running loopback apps without changing original user data."""
import base64
import hashlib
import io
import json
import sqlite3
from pathlib import Path
from uuid import uuid4

import httpx
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT.parent / 'EcoStitch-main'
REPORT = ROOT / 'docs/runtime/sprint0'


def user_data_digest():
    database = ORIGINAL / 'data/ecostitch.sqlite3'
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as db:
        contents = {
            name: db.execute(f'SELECT * FROM "{name}" ORDER BY 1').fetchall()
            for name in ('users', 'garments', 'mockup_pairs')
        }
    return hashlib.sha256(json.dumps(contents, sort_keys=True).encode()).hexdigest()


def main():
    results = {}
    before = user_data_digest()
    with httpx.Client(timeout=20) as client:
        for port in (8000, 8001):
            response = client.get(f'http://127.0.0.1:{port}/health')
            assert response.status_code == 200 and response.json()['database'] == 'sqlite'
            results[f'api_{port}'] = 'healthy'
        for port in (8080, 8081):
            response = client.get(f'http://127.0.0.1:{port}/')
            assert response.status_code == 200 and '<html' in response.text.lower()
            assert ('runtime-config.js' in response.text) == (port == 8081)
            results[f'web_{port}'] = 'available'
        config = client.get('http://127.0.0.1:8081/runtime-config.js')
        assert config.status_code == 200 and ':8001' in config.text

        # A sentinel represents an existing original-app browser cookie.
        client.cookies.set('ecostitch_session', 'original-cookie-sentinel', domain='127.0.0.1', path='/')
        response = client.post('http://127.0.0.1:8001/auth/register',
            headers={'Origin': 'http://127.0.0.1:8081'},
            json={'email': f'sprint0-{uuid4().hex}@example.test',
                  'password': uuid4().hex, 'name': 'Sprint zero isolation fixture'})
        assert response.status_code == 201, response.status_code
        assert 'ecostitch_ai_v1_session=' in response.headers.get('set-cookie', '')
        assert client.cookies.get('ecostitch_session') == 'original-cookie-sentinel'
        assert client.get('http://127.0.0.1:8001/auth/me').status_code == 200
        assert client.get('http://127.0.0.1:8000/auth/me').status_code == 401
        results['session_isolation'] = 'passed'

        image = io.BytesIO()
        Image.new('RGB', (40, 50), '#34536E').save(image, format='PNG')
        response = client.post('http://127.0.0.1:8001/local/garments',
            headers={'Origin': 'http://127.0.0.1:8081'},
            json={'image_data': base64.b64encode(image.getvalue()).decode(),
                  'garment_type': 'jeans', 'size_label': 'M'})
        assert response.status_code == 201, response.status_code
        garment = response.json()
        asset = garment['image_url']
        asset_url = asset if asset.startswith('/local/') else '/local/files/' + asset
        assert client.get('http://127.0.0.1:8001' + asset_url).status_code == 200
        assert client.get('http://127.0.0.1:8000' + asset_url).status_code == 401
        assert (ROOT / 'data/files' / asset.removeprefix('/local/files/')).is_file()
        assert not (ORIGINAL / 'data/files' / asset.removeprefix('/local/files/')).exists()
        results['database_and_upload_isolation'] = 'passed'

    assert before == user_data_digest(), 'Original user records changed during isolation checks'
    results['original_user_records'] = 'unchanged during checks'
    results['ai_fixture'] = 'Synthetic account and upload retained only in ignored AI V1 data/'
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / 'live-isolation.json').write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
