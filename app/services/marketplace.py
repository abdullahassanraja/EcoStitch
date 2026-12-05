"""Authenticated marketplace catalogue, separate from private garment projects."""
import base64
import binascii
import io
from uuid import uuid4
from PIL import Image,ImageOps,UnidentifiedImageError
from app.services import local_store,auth_service

CATEGORIES=('Bag','Accessory','Home','Clothing')


def schema(db):
    db.execute("CREATE TABLE IF NOT EXISTS marketplace_listings (id TEXT PRIMARY KEY,seller_id TEXT NOT NULL REFERENCES users(id),title TEXT NOT NULL,description TEXT NOT NULL,category TEXT NOT NULL,price_minor INTEGER NOT NULL CHECK(price_minor>0),currency TEXT NOT NULL DEFAULT 'PKR',status TEXT NOT NULL,version INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)")
    columns={row[1] for row in db.execute('PRAGMA table_info(marketplace_listings)')}
    if 'available_stock' not in columns:db.execute('ALTER TABLE marketplace_listings ADD COLUMN available_stock INTEGER NOT NULL DEFAULT 1 CHECK(available_stock>=0)')
    if 'delivery_fee_minor' not in columns:db.execute('ALTER TABLE marketplace_listings ADD COLUMN delivery_fee_minor INTEGER NOT NULL DEFAULT 0 CHECK(delivery_fee_minor>=0)')
    if 'moderation_hidden' not in columns:db.execute('ALTER TABLE marketplace_listings ADD COLUMN moderation_hidden INTEGER NOT NULL DEFAULT 0')
    if 'moderation_reason' not in columns:db.execute("ALTER TABLE marketplace_listings ADD COLUMN moderation_reason TEXT NOT NULL DEFAULT ''")
    db.execute('CREATE TABLE IF NOT EXISTS marketplace_photos (id TEXT PRIMARY KEY,listing_id TEXT NOT NULL REFERENCES marketplace_listings(id),path TEXT NOT NULL,position INTEGER NOT NULL)')
    db.execute('CREATE INDEX IF NOT EXISTS marketplace_published ON marketplace_listings(status,created_at)')
    db.execute('CREATE INDEX IF NOT EXISTS marketplace_seller ON marketplace_listings(seller_id,status)')


def _viewer():
    identifier=auth_service.actor.get()
    if not identifier:raise PermissionError('Sign in to continue')
    return identifier


def _photo_bytes(value):
    try:
        raw=base64.b64decode(value.split(',',1)[-1],validate=True)
        if len(raw)>6_000_000:raise ValueError('Each photo must be at most 6 MB')
        image=Image.open(io.BytesIO(raw))
        if image.format not in ('JPEG','PNG','WEBP'):raise ValueError('Use JPEG, PNG or WebP photos')
        if image.width*image.height>25_000_000:raise ValueError('Photo exceeds 25 megapixels')
        image=ImageOps.exif_transpose(image).convert('RGBA');image.thumbnail((1600,1600))
        background=Image.new('RGB',image.size,'white');background.paste(image,mask=image.getchannel('A'))
        out=io.BytesIO();background.save(out,format='JPEG',quality=88)
        return out.getvalue()
    except (binascii.Error,UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
        raise ValueError('Use a valid JPEG, PNG or WebP photo') from exc


def _serialize(db,row):
    data=dict(row);data['is_owner']=data['seller_id']==_viewer()
    if not data['is_owner']:data.pop('moderation_reason',None)
    data['seller']={'id':data.pop('seller_id'),'name':data.pop('seller_name')}
    data['photos']=[{'id':p['id'],'url':'/marketplace/media/'+p['id']} for p in db.execute('SELECT id FROM marketplace_photos WHERE listing_id=? ORDER BY position',(data['id'],))]
    return data


SELECT='SELECT l.*,u.name AS seller_name FROM marketplace_listings l JOIN users u ON u.id=l.seller_id'


def get_listing(identifier):
    viewer=_viewer()
    with local_store.connection() as db:
        row=db.execute(SELECT+' WHERE l.id=?',(identifier,)).fetchone()
        if not row or ((row['status']!='published' or row['moderation_hidden']) and row['seller_id']!=viewer):raise LookupError('Listing not found')
        return _serialize(db,row)


def listings(query='',category=None,sort='newest',mine=False,status=None,page=1,page_size=12,seller=None):
    viewer=_viewer();clauses=[];args=[]
    if mine:
        clauses.append('l.seller_id=?');args.append(viewer)
        if status:clauses.append('l.status=?');args.append(status)
    else:clauses.extend(["l.status='published'","l.moderation_hidden=0"])
    if seller:clauses.append('l.seller_id=?');args.append(seller)
    if category:clauses.append('l.category=?');args.append(category)
    if query.strip():clauses.append("instr(lower(l.title||' '||l.description),lower(?))>0");args.append(query.strip())
    where=' WHERE '+' AND '.join(clauses)
    ordering={'newest':'l.created_at DESC,l.id','price_asc':'l.price_minor,l.id','price_desc':'l.price_minor DESC,l.id'}[sort]
    with local_store.connection() as db:
        total=db.execute('SELECT COUNT(*) FROM marketplace_listings l'+where,args).fetchone()[0]
        rows=db.execute(SELECT+where+' ORDER BY '+ordering+' LIMIT ? OFFSET ?',[*args,page_size,(page-1)*page_size]).fetchall()
        return {'items':[_serialize(db,row) for row in rows],'total':total,'page':page,'page_size':page_size,'has_more':page*page_size<total}


def save(payload,identifier=None):
    viewer=_viewer();identifier=identifier or str(uuid4());creating=payload.get('version') is None
    title=' '.join(payload['title'].split());description=payload['description'].strip()
    if not 3<=len(title)<=100 or not 10<=len(description)<=2000:raise ValueError('Use a title of 3-100 characters and a description of 10-2000 characters')
    photos=[_photo_bytes(value) for value in payload.get('images',[])]
    stored=[]
    try:
        # Decode/validate every image before creating files or changing the listing.
        for position,data in enumerate(photos):
            photo_id=str(uuid4());path=f'marketplace/{identifier}/{photo_id}.jpg'
            local_store.upload_storage_file(path,data,'image/jpeg');stored.append((photo_id,path,position))
        with local_store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            existing=db.execute('SELECT * FROM marketplace_listings WHERE id=?',(identifier,)).fetchone()
            if creating and existing:raise ValueError('Listing already exists')
            if not creating and (not existing or existing['seller_id']!=viewer):raise LookupError('Listing not found')
            if existing and existing['version']!=payload['version']:raise ValueError('Listing changed in another window. Reopen it and try again.')
            if existing and existing['moderation_hidden'] and payload['status']=='published':raise ValueError('This listing is hidden by an administrator. Save changes as draft and contact the review team.')
            photo_count=len(stored) if stored else db.execute('SELECT COUNT(*) FROM marketplace_photos WHERE listing_id=?',(identifier,)).fetchone()[0]
            if payload['status']=='published' and photo_count==0:raise ValueError('Add at least one photo before publishing')
            now=local_store.now()
            if creating:
                db.execute('INSERT INTO marketplace_listings (id,seller_id,title,description,category,price_minor,currency,status,version,created_at,updated_at,available_stock,delivery_fee_minor) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',(identifier,viewer,title,description,payload['category'],payload['price_minor'],'PKR',payload['status'],1,now,now,payload['available_stock'] if payload.get('available_stock') is not None else 1,payload['delivery_fee_minor'] if payload.get('delivery_fee_minor') is not None else 0))
            else:
                db.execute('UPDATE marketplace_listings SET title=?,description=?,category=?,price_minor=?,status=?,available_stock=?,delivery_fee_minor=?,version=version+1,updated_at=? WHERE id=?',(title,description,payload['category'],payload['price_minor'],payload['status'],payload['available_stock'] if payload.get('available_stock') is not None else existing['available_stock'],payload['delivery_fee_minor'] if payload.get('delivery_fee_minor') is not None else existing['delivery_fee_minor'],now,identifier))
            if stored:
                db.execute('DELETE FROM marketplace_photos WHERE listing_id=?',(identifier,))
                db.executemany('INSERT INTO marketplace_photos VALUES (?,?,?,?)',[(pid,identifier,path,index) for pid,path,index in stored])
        return get_listing(identifier)
    except Exception:
        for pid,path,index in stored:
            local_store.file_path(path).unlink(missing_ok=True)
            with local_store.connection() as db:db.execute('DELETE FROM asset_owners WHERE path=?',(path,))
        raise


def set_status(identifier,status,version):
    viewer=_viewer()
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM marketplace_listings WHERE id=? AND seller_id=?',(identifier,viewer)).fetchone()
        if not row:raise LookupError('Listing not found')
        if row['version']!=version:raise ValueError('Listing changed. Refresh your listings and try again.')
        db.execute('UPDATE marketplace_listings SET status=?,version=version+1,updated_at=? WHERE id=?',(status,local_store.now(),identifier))
    return get_listing(identifier)


def photo(identifier):
    viewer=_viewer()
    with local_store.connection() as db:
        row=db.execute('SELECT p.path,l.status,l.seller_id,l.moderation_hidden FROM marketplace_photos p JOIN marketplace_listings l ON l.id=p.listing_id WHERE p.id=?',(identifier,)).fetchone()
    from app.services.moderation import is_admin
    if not row or ((row['status']!='published' or row['moderation_hidden']) and row['seller_id']!=viewer and not is_admin()):raise LookupError('Photo not found')
    path=local_store.file_path(row['path'])
    if not path.is_file():raise LookupError('Photo not found')
    return path


def seller(identifier):
    _viewer()
    with local_store.connection() as db:
        row=db.execute('SELECT name FROM users WHERE id=?',(identifier,)).fetchone()
        count=db.execute("SELECT COUNT(*) FROM marketplace_listings WHERE seller_id=? AND status='published' AND moderation_hidden=0",(identifier,)).fetchone()[0]
    if not row or not count:raise LookupError('Seller not found')
    return {'id':identifier,'name':row['name'],'published_listings':count}
