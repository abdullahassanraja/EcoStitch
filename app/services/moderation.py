"""Private reports and admin review. Review never changes listing visibility."""
import os
from uuid import uuid4
from app.services import local_store,marketplace


def schema(db):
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
