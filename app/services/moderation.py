"""Private reports and admin review. Review never changes listing visibility."""
import os
from uuid import uuid4
from app.services import local_store,marketplace


def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS marketplace_moderation_events (id TEXT PRIMARY KEY,listing_id TEXT NOT NULL REFERENCES marketplace_listings(id),admin_id TEXT NOT NULL REFERENCES users(id),action TEXT NOT NULL,note TEXT NOT NULL,created_at TEXT NOT NULL)')
    db.execute("CREATE TABLE IF NOT EXISTS marketplace_reports (id TEXT PRIMARY KEY,listing_id TEXT NOT NULL REFERENCES marketplace_listings(id),reporter_id TEXT NOT NULL REFERENCES users(id),reason TEXT NOT NULL,details TEXT NOT NULL,title_snapshot TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'open',review_note TEXT NOT NULL DEFAULT '',reviewer_id TEXT,version INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,reviewed_at TEXT,UNIQUE(listing_id,reporter_id))")


def is_admin():
    viewer=marketplace._viewer()
    return viewer in {v.strip() for v in os.getenv('ECOSTITCH_ADMIN_USER_IDS','').split(',') if v.strip()}


def require_admin():
    if not is_admin():raise PermissionError('Administrator access required')


def create(identifier,reason,details):
    listing=marketplace.get_listing(identifier);viewer=marketplace._viewer()
    if listing['is_owner'] or listing['status']!='published':raise ValueError('Report another seller’s published listing')
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        existing=db.execute('SELECT id FROM marketplace_reports WHERE listing_id=? AND reporter_id=?',(identifier,viewer)).fetchone()
        if existing:return {'id':existing['id'],'message':'You have already reported this listing.'}
        if db.execute('SELECT COUNT(*) FROM marketplace_reports WHERE reporter_id=? AND created_at>=?',(viewer,local_store.now()[:10])).fetchone()[0]>=20:raise ValueError('Daily report limit reached. Try again tomorrow.')
        report_id=str(uuid4())
        db.execute('INSERT INTO marketplace_reports (id,listing_id,reporter_id,reason,details,title_snapshot,created_at) VALUES (?,?,?,?,?,?,?)',(report_id,identifier,viewer,reason,details.strip(),listing['title'],local_store.now()))
        return {'id':report_id,'message':'Report sent for review. Thank you.'}


def queue(status,page):
    require_admin()
    with local_store.connection() as db:
        total=db.execute('SELECT COUNT(*) FROM marketplace_reports WHERE status=?',(status,)).fetchone()[0]
        rows=db.execute('SELECT id,listing_id,reason,details,title_snapshot,status,review_note,version,created_at,reviewed_at FROM marketplace_reports WHERE status=? ORDER BY created_at,id LIMIT 12 OFFSET ?',(status,(page-1)*12)).fetchall()
        return {'items':[dict(r) for r in rows],'total':total,'page':page,'has_more':page*12<total}


def review(identifier,status,note,version):
    require_admin();note=note.strip()
    if len(note)<3:raise ValueError('Add a review note of at least three characters')
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM marketplace_reports WHERE id=?',(identifier,)).fetchone()
        if not row:raise LookupError('Report not found')
        if row['version']!=version or row['status']!='open':raise ValueError('Report changed. Refresh the queue.')
        db.execute('UPDATE marketplace_reports SET status=?,review_note=?,reviewer_id=?,reviewed_at=?,version=version+1 WHERE id=?',(status,note,marketplace._viewer(),local_store.now(),identifier))
    return {'id':identifier,'status':status}


def listing_queue(hidden,page):
    require_admin()
    where="l.moderation_hidden=1" if hidden else "l.moderation_hidden=0 AND l.status='published'"
    with local_store.connection() as db:
        count=db.execute('SELECT COUNT(*) FROM marketplace_listings l WHERE '+where).fetchone()[0]
        rows=db.execute(marketplace.SELECT+' WHERE '+where+' ORDER BY l.updated_at DESC,l.id LIMIT 12 OFFSET ?',((page-1)*12,)).fetchall()
        return {'items':[_listing(db,row) for row in rows],'page':page,'total':count,'has_more':page*12<count}


def _listing(db,row):
    data=marketplace._serialize(db,row)
    data['moderation_reason']=row['moderation_reason']
    data['moderation_events']=[dict(r) for r in db.execute('SELECT action,note,created_at FROM marketplace_moderation_events WHERE listing_id=? ORDER BY rowid',(row['id'],))]
    return data


def listing_detail(identifier):
    require_admin()
    with local_store.connection() as db:
        row=db.execute(marketplace.SELECT+' WHERE l.id=?',(identifier,)).fetchone()
        if not row:raise LookupError('Listing not found')
        return _listing(db,row)


def visibility(identifier,hidden,note,version):
    require_admin();note=' '.join(note.split())
    if len(note)<5:raise ValueError('Record a reason of at least five characters')
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM marketplace_listings WHERE id=?',(identifier,)).fetchone()
        if not row:raise LookupError('Listing not found')
        if row['version']!=version:raise ValueError('Listing changed. Refresh before moderating.')
        if bool(row['moderation_hidden'])==hidden:raise ValueError('Listing already has this visibility')
        if hidden and row['status']!='published':raise ValueError('Only published listings can be hidden')
        now=local_store.now()
        db.execute('UPDATE marketplace_listings SET moderation_hidden=?,moderation_reason=?,status=?,version=version+1,updated_at=? WHERE id=?',(int(hidden),note,row['status'] if hidden else 'draft',now,identifier))
        db.execute('INSERT INTO marketplace_moderation_events VALUES (?,?,?,?,?,?)',(str(uuid4()),identifier,marketplace._viewer(),'hide' if hidden else 'restore_to_draft',note,now))
    return listing_detail(identifier)
