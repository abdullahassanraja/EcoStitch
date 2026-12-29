"""Private owner-scoped inputs, independent of the core upcycling pipeline."""
import json
import os
from pathlib import Path
from uuid import uuid4
from app.services import local_store, auth_service
from app.services.marketplace import _photo_bytes

CATEGORIES = ('tops', 'bottoms', 'one-pieces', 'tote')


def capabilities():
    from app.services import try_on_jobs
    available=try_on_jobs.available()
    return {'generation_available': available, 'status': 'hosted_configured' if available else 'worker_not_deployed',
            'models': [{'id': 'fashn-vton-1.5', 'categories': list(CATEGORIES[:3]),
                        'status': 'hosted_optional'},
                       {'id': 'omnitry', 'categories': ['tote'], 'status': 'evaluation_required'}],
            'avatars': [], 'max_image_bytes': 6_000_000,
            'provider':'https://huggingface.co/spaces/fashn-ai/fashn-vton-1.5',
            'message': 'Optional hosted image synthesis; remote consent required. GPU queues and free quotas vary. This is not a fit guarantee.'}


def private_path(path):
    if not path.startswith('private-try-on/'):
        return local_store.file_path(path)  # Preserve existing preparations.
    root=Path(os.getenv('ECOSTITCH_TRY_ON_DIR','E:/EcoStitch-local/try-on-private')).resolve()
    target=(root/path.removeprefix('private-try-on/')).resolve()
    if root not in target.parents:raise ValueError('Invalid private image path')
    return target


def _owner():
    owner = auth_service.actor.get()
    if not owner:
        raise PermissionError('Sign in to continue')
    return owner


def _schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS try_on_inputs '
               '(id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES users(id), '
               'category TEXT NOT NULL, created_at TEXT NOT NULL, paths TEXT NOT NULL)')
    db.execute('CREATE INDEX IF NOT EXISTS try_on_inputs_owner ON try_on_inputs(owner_id)')


def prepare(person, product, category):
    owner = _owner()
    if category not in CATEGORIES:
        raise ValueError('Unsupported try-on category')
    # Decode both before writing: invalid second input must not leave a first file.
    images = [_photo_bytes(value) for value in (person, product)]
    identifier = str(uuid4())
    paths = [f'private-try-on/{owner}/{identifier}/{kind}.jpg' for kind in ('person', 'product')]
    with local_store.connection() as db:
        _schema(db)
        if db.execute('SELECT count(*) FROM try_on_inputs WHERE owner_id=?', (owner,)).fetchone()[0] >= 20:
            raise ValueError('Delete an existing preparation before adding more (limit 20)')
        try:
            for path, raw in zip(paths, images):
                target = private_path(path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            db.execute('INSERT INTO try_on_inputs VALUES (?,?,?,?,?)',
                       (identifier, owner, category, local_store.now(), json.dumps(paths)))
        except Exception:
            for path in paths:
                private_path(path).unlink(missing_ok=True)
            raise
    return {'id': identifier, 'category': category, 'status': 'prepared',
            'person_url': f'/try-on/inputs/{identifier}/person',
            'product_url': f'/try-on/inputs/{identifier}/product',
            'generation_available': capabilities()['generation_available']}


def owned(identifier):
    with local_store.connection() as db:
        _schema(db)
        row = db.execute('SELECT * FROM try_on_inputs WHERE id=? AND owner_id=?',
                         (identifier, _owner())).fetchone()
        if not row:
            raise LookupError('Try-on preparation not found')
        return dict(row)


def preparations():
    with local_store.connection() as db:
        _schema(db)
        return [dict(row) for row in db.execute('SELECT id,category,created_at FROM try_on_inputs WHERE owner_id=? ORDER BY created_at DESC',(_owner(),))]


def image_path(identifier, kind):
    row = owned(identifier)
    if kind not in ('person', 'product'):
        raise LookupError('Image not found')
    return private_path(json.loads(row['paths'])[0 if kind == 'person' else 1])


def delete(identifier):
    row = owned(identifier)
    from app.services import try_on_jobs
    with try_on_jobs.LOCK:
        try_on_jobs.delete_for_input(identifier,row['owner_id'])
        with local_store.connection() as db:
            db.execute('DELETE FROM try_on_inputs WHERE id=? AND owner_id=?', (identifier, _owner()))
    for path in json.loads(row['paths']):
        private_path(path).unlink(missing_ok=True)
    return {'deleted': True}
