"""Independent owner-scoped jobs for the optional hosted try-on service."""
import base64
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
from threading import Lock,Timer
from time import perf_counter
from uuid import uuid4
from app.services import local_store,try_on
from app.services.marketplace import _photo_bytes

ROOT=Path(__file__).resolve().parents[2]
CONFIG=json.loads((ROOT/'config/try_on.json').read_text())
POOL=ThreadPoolExecutor(max_workers=1,thread_name_prefix='hosted-tryon')
LOCK=Lock();EPOCH=str(uuid4())
ACTIVE=('queued','processing')
MESSAGES={'quota':'Hugging Face GPU quota is exhausted. Wait for quota renewal; no automatic resubmission was made.',
    'authentication':'The hosted Space requires valid server-side Hugging Face credentials.',
    'timeout':'The hosted request timed out. No result was saved; remote processing may still finish. Try again later.',
    'queue_full':'The GPU queue is full. Try again later.',
    'invalid_response':'The hosted service did not return a valid image.',
    'provider_unavailable':'The hosted service is unavailable. Please try again later.',
    'restarted':'The application restarted during this job. Submit a new request when ready.'}


def python():return Path(os.getenv('ECOSTITCH_VTON_PYTHON','E:/EcoStitch-local/sprint10-env/Scripts/python.exe'))
def available():return python().is_file()


def schema(db):
    try_on._schema(db)
    db.execute('CREATE TABLE IF NOT EXISTS try_on_jobs (id TEXT PRIMARY KEY,owner_id TEXT NOT NULL REFERENCES users(id),input_id TEXT NOT NULL REFERENCES try_on_inputs(id),document TEXT NOT NULL)')


def directory(owner,input_id,identifier):
    return try_on.private_path(f'private-try-on/{owner}/{input_id}/jobs/{identifier}/result.jpg').parent


def save(db,doc):
    db.execute('UPDATE try_on_jobs SET document=? WHERE id=? AND owner_id=?',(json.dumps(doc),doc['id'],doc['owner_id']))


def public(doc):
    value={k:v for k,v in doc.items() if k not in ('owner_id','epoch')}
    value.update(person_url=f"/try-on/inputs/{doc['input_id']}/person",product_url=f"/try-on/inputs/{doc['input_id']}/product")
    value['result_url']=f"/try-on/jobs/{doc['id']}/image" if doc['status']=='completed' else None
    return value


def owned(db,identifier):
    schema(db);row=db.execute('SELECT document FROM try_on_jobs WHERE id=? AND owner_id=?',(identifier,try_on._owner())).fetchone()
    if not row:raise LookupError('Try-on job not found')
    doc=json.loads(row['document'])
    if doc['status'] in ACTIVE and doc['epoch']!=EPOCH:
        doc.update(status='failed',error_code='restarted',message=MESSAGES['restarted']);save(db,doc)
    return doc


def state(identifier):
    with local_store.connection() as db:return public(owned(db,identifier))


def history():
    with local_store.connection() as db:
        schema(db);ids=[r['id'] for r in db.execute('SELECT id FROM try_on_jobs WHERE owner_id=? ORDER BY rowid DESC LIMIT 40',(try_on._owner(),))]
        return [public(owned(db,identifier)) for identifier in ids]


def create(input_id,consent,photo_type,project_id=None):
    if consent is not True:raise ValueError('Explicit consent to send both photographs to Hugging Face is required')
    source=try_on.owned(input_id)
    paths=[str(try_on.private_path(p)) for p in json.loads(source['paths'])]
    if not all(Path(path).is_file() for path in paths):raise ValueError('Prepared images are unavailable; upload them again')
    if source['category'] not in try_on.CATEGORIES[:3]:raise ValueError('Hosted try-on supports tops, bottoms and one-pieces only')
    if photo_type not in ('model','flat-lay'):raise ValueError('Unsupported garment photo type')
    if not available():raise ValueError('Hosted client is not configured; see docs/SPRINT10_SETUP.md')
    if project_id:
        from app.services.segmentation_store import project
        project(project_id)  # Ownership only; no upcycling-stage dependency.
    owner=source['owner_id'];identifier=str(uuid4())
    with LOCK,local_store.connection() as db:
        schema(db);db.execute('BEGIN IMMEDIATE')
        rows=[json.loads(r['document']) for r in db.execute('SELECT document FROM try_on_jobs')]
        pending=[r for r in rows if r['status'] in ACTIVE and r['epoch']==EPOCH]
        if any(r['owner_id']==owner for r in pending):raise ValueError('Your current try-on request is still pending')
        if len(pending)>=CONFIG['maximum_pending']:raise ValueError('The local try-on queue is full. Try again later')
        if not db.execute('SELECT id FROM try_on_inputs WHERE id=? AND owner_id=?',(input_id,owner)).fetchone():raise LookupError('Try-on preparation not found')
        doc=dict(id=identifier,owner_id=owner,input_id=input_id,project_id=project_id,epoch=EPOCH,status='queued',saved=False,
            created_at=local_store.now(),consent_at=local_store.now(),remote_processing_consent=True,
            provider='https://huggingface.co/spaces/'+CONFIG['space'],configuration=CONFIG,photo_type=photo_type,
            category=source['category'],message='Waiting for the hosted GPU service',error_code=None)
        db.execute('INSERT INTO try_on_jobs VALUES (?,?,?,?)',(identifier,owner,input_id,json.dumps(doc)))
    try:POOL.submit(run,doc,paths)
    except RuntimeError:
        update(doc,status='failed',error_code='provider_unavailable',message=MESSAGES['provider_unavailable'])
    return state(identifier)


def update(doc,**values):
    doc.update(values)
    with local_store.connection() as db:schema(db);save(db,doc)


def run(doc,paths):
    started=perf_counter();folder=directory(doc['owner_id'],doc['input_id'],doc['id']);download=folder/'provider'
    process=None;timer=None;result=None;error=None
    try:
        download.mkdir(parents=True,exist_ok=True)
        env=os.environ.copy();env.update(TEMP=str(download),TMP=str(download),HF_HOME=str(download/'hf'),HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',PYTHONDONTWRITEBYTECODE='1')
        process=subprocess.Popen([str(python()),'-u',str(ROOT/'scripts/try_on_worker.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,text=True,encoding='utf-8',env=env,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        timer=Timer(CONFIG['worker_timeout_seconds'],process.kill);timer.daemon=True;timer.start()
        process.stdin.write(json.dumps(dict(config=CONFIG,person=paths[0],product=paths[1],category=doc['category'],photo_type=doc['photo_type'],output_dir=str(download)))+'\n');process.stdin.close()
        for line in process.stdout:
            try:value=json.loads(line)
            except ValueError:continue
            if value.get('state') in ACTIVE:update(doc,status=value['state'],message='Generating on the hosted GPU' if value['state']=='processing' else 'Waiting for the hosted GPU service')
            if value.get('error'):error=value['error']
            if value.get('result'):result=Path(value['result']).resolve()
        process.wait(timeout=5)
        if result is None:
            code=error if error in MESSAGES else 'timeout' if perf_counter()-started>=CONFIG['worker_timeout_seconds'] else 'provider_unavailable'
            raise ValueError(code)
        if download.resolve() not in result.parents or not result.is_file() or result.stat().st_size>6_000_000:raise ValueError('invalid_response')
        try:raw=_photo_bytes(base64.b64encode(result.read_bytes()).decode())
        except ValueError as exc:raise ValueError('invalid_response') from exc
        (folder/'result.jpg').write_bytes(raw)
        update(doc,status='completed',message='Illustrative preview ready; not a fit or sizing guarantee',completed_at=local_store.now(),elapsed_seconds=round(perf_counter()-started,3))
    except Exception as exc:
        code=str(exc) if str(exc) in MESSAGES else 'provider_unavailable'
        update(doc,status='failed',error_code=code,message=MESSAGES[code],elapsed_seconds=round(perf_counter()-started,3))
    finally:
        if timer:timer.cancel()
        if process is not None and process.poll() is None:process.kill();process.wait(timeout=5)
        shutil.rmtree(download,ignore_errors=True)


def image(identifier):
    with local_store.connection() as db:doc=owned(db,identifier)
    if doc['status']!='completed':raise ValueError('This request has no generated image')
    path=directory(doc['owner_id'],doc['input_id'],doc['id'])/'result.jpg'
    if not path.is_file():raise LookupError('Generated image is unavailable')
    return path


def mark_saved(identifier):
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        doc=owned(db,identifier)
        if doc['status']!='completed':raise ValueError('Only completed previews can be saved')
        doc['saved']=True;save(db,doc)
    return public(doc)


def rename(identifier,name):
    name=name.strip()
    if not name:raise ValueError('Enter a project name.')
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        doc=owned(db,identifier)
        if doc['status']!='completed':raise ValueError('Only completed previews can be renamed')
        doc['project_name']=name
        save(db,doc)
    return public(doc)


def delete_for_input(input_id,owner):
    # Caller holds LOCK, so a submission cannot race input deletion.
    with local_store.connection() as db:
        schema(db);docs=[json.loads(r['document']) for r in db.execute('SELECT document FROM try_on_jobs WHERE input_id=? AND owner_id=?',(input_id,owner))]
        if any(d['status'] in ACTIVE and d['epoch']==EPOCH for d in docs):raise ValueError('Wait for the active try-on request before deleting its inputs')
        db.execute('DELETE FROM try_on_jobs WHERE input_id=? AND owner_id=?',(input_id,owner))
    for doc in docs:shutil.rmtree(directory(owner,input_id,doc['id']),ignore_errors=True)
