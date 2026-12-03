"""SQLite repository and filesystem storage for the local EcoStitch app."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from urllib.parse import quote, unquote, urlparse

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / 'data'


def data_dir():
    return Path(os.getenv('ECOSTITCH_DATA_DIR', str(DEFAULT_DATA_DIR))).resolve()


@contextmanager
def connection():
    root = data_dir()
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / 'ecostitch.sqlite3', timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('CREATE TABLE IF NOT EXISTS garments (id TEXT PRIMARY KEY, document TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS mockup_pairs (id TEXT PRIMARY KEY, garment_id TEXT NOT NULL REFERENCES garments(id), document TEXT NOT NULL, created_at TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS size_standards (garment_type TEXT NOT NULL, size_label TEXT NOT NULL, dimensions TEXT NOT NULL, position INTEGER NOT NULL, PRIMARY KEY(garment_type,size_label))')
        db.execute('CREATE TABLE IF NOT EXISTS size_panel_templates (garment_type TEXT NOT NULL, size_label TEXT NOT NULL, panels TEXT NOT NULL, PRIMARY KEY(garment_type,size_label))')
        db.execute('CREATE TABLE IF NOT EXISTS product_templates (id TEXT PRIMARY KEY, document TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS garment_weights (garment_type TEXT PRIMARY KEY, weight_kg REAL NOT NULL CHECK(weight_kg>0))')
        db.execute('CREATE TABLE IF NOT EXISTS green_events (garment_id TEXT PRIMARY KEY REFERENCES garments(id), weight_kg REAL NOT NULL CHECK(weight_kg>0), weight_basis TEXT NOT NULL, document TEXT NOT NULL, created_at TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity=1))')
        from app.services.auth_service import schema
        schema(db)
        from app.services.marketplace import schema as marketplace_schema
        marketplace_schema(db)
        from app.services.orders import schema as orders_schema
        orders_schema(db)
        from app.services.moderation import schema as moderation_schema
        moderation_schema(db)
        from app.services.green_meter import DEFAULT_WEIGHTS
        db.executemany('INSERT OR IGNORE INTO garment_weights VALUES (?,?)', DEFAULT_WEIGHTS.items())
        db.commit()
        db.execute('PRAGMA user_version=8')
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def now():
    return datetime.now(timezone.utc).isoformat()


def file_path(storage_path):
    raw = str(storage_path)
    if raw.startswith(('http://', 'https://')):
        raw = urlparse(raw).path
    raw = unquote(raw.removeprefix('/local/files/'))
    root = (data_dir() / 'files').resolve()
    target = (root / raw).resolve()
    if not raw or target == root or root not in target.parents:
        raise ValueError('Invalid storage path')
    return target


def upload_storage_file(storage_path, file_bytes, content_type='image/png'):
    target = file_path(storage_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + '.' + uuid4().hex + '.tmp')
    try:
        temporary.write_bytes(file_bytes)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    from app.services.auth_service import actor
    if actor.get():
        with connection() as db:
            db.execute('INSERT OR REPLACE INTO asset_owners VALUES (?,?)',(str(target.relative_to(data_dir()/"files")).replace(chr(92),"/"),actor.get()))
    return storage_path


def download_garment_image(storage_path):
    return file_path(storage_path).read_bytes()


def create_signed_url(storage_path, expires_in=3600):
    # Loopback app assets; this is a local file route, not a cloud signed URL.
    file_path(storage_path)
    return '/local/files/' + quote(storage_path, safe='/')


def upload_cutout_image(storage_path, image_bytes):
    return upload_storage_file(storage_path, image_bytes)


def safe_upload_cutout_image(storage_path, image_bytes):
    return upload_cutout_image(storage_path, image_bytes)


def create_garment(image_bytes, garment_type, size_label):
    identifier = str(uuid4())
    path = f'originals/{identifier}.png'
    created = now()
    from app.services.auth_service import actor
    garment = {'id': identifier, 'user_id': actor.get() or 'local', 'garment_type': garment_type,
               'size_label': size_label, 'status': 'uploaded', 'image_url': path,
               'created_at': created, 'updated_at': created}
    upload_storage_file(path, image_bytes)
    try:
        with connection() as db:
            db.execute('INSERT INTO garments VALUES (?,?,?,?)', (identifier, json.dumps(garment), created, created))
    except Exception:
        file_path(path).unlink(missing_ok=True)
        raise
    return garment


def get_garment_by_id(garment_id):
    with connection() as db:
        row = db.execute('SELECT document FROM garments WHERE id=?', (garment_id,)).fetchone()
    from app.services.auth_service import visible
    garment=json.loads(row['document']) if row else None
    return garment if visible(garment) else None


def update_garment_status(garment_id, updates):
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT document FROM garments WHERE id=?', (garment_id,)).fetchone()
        if row is None:
            raise ValueError('Garment not found')
        garment = json.loads(row['document'])
        from app.services.auth_service import visible
        if not visible(garment):raise ValueError('Garment not found')
        garment.update({k:v for k,v in updates.items() if k not in ('id','created_at','user_id')})
        garment['updated_at'] = now()
        db.execute('UPDATE garments SET document=?,updated_at=? WHERE id=?', (json.dumps(garment), garment['updated_at'], garment_id))
    return garment


def list_garments():
    with connection() as db:
        rows = db.execute('SELECT document FROM garments ORDER BY updated_at DESC').fetchall()
    from app.services.auth_service import visible
    return [g for g in (json.loads(row['document']) for row in rows) if visible(g)][:100]


def log_mockup_pair(garment_id, photo_path, overlay_path, mockup_path):
    pair = dict(id=str(uuid4()), garment_id=garment_id, photo_path=photo_path,
                overlay_path=overlay_path, mockup_path=mockup_path, created_at=now())
    with connection() as db:
        db.execute('INSERT INTO mockup_pairs VALUES (?,?,?,?)', (pair['id'], garment_id, json.dumps(pair), pair['created_at']))
    return pair


def size_chart(garment_type):
    from app.services.panel_generator import generate_panels_for_garment, SIZE_SCALE_FACTORS, SUPPORTED_GARMENTS
    if garment_type not in SUPPORTED_GARMENTS:
        raise ValueError('Unsupported garment type')
    templates = [(size, generate_panels_for_garment(garment_type, size)) for size in SIZE_SCALE_FACTORS]
    with connection() as db:
        for position, (size, panels) in enumerate(templates):
            main = next(p for p in panels if p['id'] == 'A1')
            dims = {'panel_width_cm': main['dimensions_cm']['width'], 'panel_height_cm': main['dimensions_cm']['height']}
            db.execute('INSERT OR IGNORE INTO size_standards VALUES (?,?,?,?)', (garment_type, size, json.dumps(dims), position))
        rows = db.execute('SELECT size_label,dimensions FROM size_standards WHERE garment_type=? ORDER BY position', (garment_type,)).fetchall()
    return [{'size_label':r['size_label'], 'dimensions':json.loads(r['dimensions']),
             'measurement_basis':'standard_size_template_estimate'} for r in rows]


def size_panels(garment_type, size_label, seed):
    """Persist complete standard-size panel dimensions; existing records are authoritative."""
    with connection() as db:
        db.execute('INSERT OR IGNORE INTO size_panel_templates VALUES (?,?,?)',
                   (garment_type, size_label, json.dumps(seed)))
        row = db.execute('SELECT panels FROM size_panel_templates WHERE garment_type=? AND size_label=?',
                         (garment_type, size_label)).fetchone()
    return json.loads(row['panels'])
