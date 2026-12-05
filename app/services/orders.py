"""Atomic stock reservation and private cash-on-delivery order state machine."""
import hashlib
import json
from uuid import uuid4
from app.services import local_store,marketplace

STATUSES=('pending','confirmed','dispatched','delivered','cancelled','rejected')


def schema(db):
    db.execute("CREATE TABLE IF NOT EXISTS marketplace_orders (id TEXT PRIMARY KEY,buyer_id TEXT NOT NULL REFERENCES users(id),seller_id TEXT NOT NULL REFERENCES users(id),listing_id TEXT NOT NULL REFERENCES marketplace_listings(id),quantity INTEGER NOT NULL CHECK(quantity>0),unit_price_minor INTEGER NOT NULL,delivery_fee_minor INTEGER NOT NULL,total_minor INTEGER NOT NULL,currency TEXT NOT NULL DEFAULT 'PKR',status TEXT NOT NULL DEFAULT 'pending',payment_status TEXT NOT NULL DEFAULT 'due_on_delivery',delivery TEXT NOT NULL,snapshot TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,version INTEGER NOT NULL DEFAULT 1,stock_released INTEGER NOT NULL DEFAULT 0,tracking TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL,updated_at TEXT NOT NULL,UNIQUE(buyer_id,idempotency_key))")
    db.execute('CREATE TABLE IF NOT EXISTS marketplace_order_events (id TEXT PRIMARY KEY,order_id TEXT NOT NULL REFERENCES marketplace_orders(id),actor_role TEXT NOT NULL,action TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL)')
    db.execute('CREATE INDEX IF NOT EXISTS orders_buyer ON marketplace_orders(buyer_id,created_at)')
    db.execute('CREATE INDEX IF NOT EXISTS orders_seller ON marketplace_orders(seller_id,created_at)')


def _serialize(db,row):
    viewer=marketplace._viewer();data=dict(row)
    data['role']='buyer' if data['buyer_id']==viewer else 'seller'
    data['delivery']=json.loads(data['delivery']);data['product']=json.loads(data.pop('snapshot'))
    has_photo=bool(data['product'].pop('photo_path',None));data['product']['photo_url']='/marketplace/orders/'+data['id']+'/photo' if has_photo else None
    data['tracking']=json.loads(data['tracking'])
    for key in ('request_hash','idempotency_key','stock_released'):data.pop(key,None)
    data['buyer']={'name':db.execute('SELECT name FROM users WHERE id=?',(data.pop('buyer_id'),)).fetchone()[0]}
    data['seller']={'name':db.execute('SELECT name FROM users WHERE id=?',(data.pop('seller_id'),)).fetchone()[0]}
    actions=[]
    if data['role']=='buyer' and data['status'] in ('pending','confirmed'):actions=['cancel']
    elif data['role']=='seller':actions={'pending':['confirm','reject'],'confirmed':['dispatch','cancel'],'dispatched':['deliver']}.get(data['status'],[])
    data['allowed_actions']=actions
    data['events']=[dict(event) for event in db.execute('SELECT actor_role,action,status,created_at FROM marketplace_order_events WHERE order_id=? ORDER BY rowid',(data['id'],))]
    return data


def _get(db,identifier):
    viewer=marketplace._viewer()
    row=db.execute('SELECT * FROM marketplace_orders WHERE id=? AND (buyer_id=? OR seller_id=?)',(identifier,viewer,viewer)).fetchone()
    if not row:raise LookupError('Order not found')
    return row


def get_order(identifier):
    with local_store.connection() as db:return _serialize(db,_get(db,identifier))


def create(payload):
    buyer=marketplace._viewer();normalized=json.dumps(payload,sort_keys=True,separators=(',',':'))
    fingerprint=hashlib.sha256(normalized.encode()).hexdigest()
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        previous=db.execute('SELECT * FROM marketplace_orders WHERE buyer_id=? AND idempotency_key=?',(buyer,payload['idempotency_key'])).fetchone()
        if previous:
            if previous['request_hash']!=fingerprint:raise ValueError('This checkout reference was already used for different order details')
            return _serialize(db,previous)
        listing=db.execute("SELECT * FROM marketplace_listings WHERE id=? AND status='published' AND moderation_hidden=0",(payload['listing_id'],)).fetchone()
        if not listing:raise LookupError('Listing is no longer available')
        if listing['seller_id']==buyer:raise ValueError('You cannot order your own listing')
        if listing['version']!=payload['listing_version']:raise ValueError('The listing changed. Reopen it and review the current price and stock.')
        quantity=payload['quantity']
        if listing['available_stock']<quantity:raise ValueError('Not enough stock remains. Refresh this listing.')
        photo=db.execute('SELECT path FROM marketplace_photos WHERE listing_id=? ORDER BY position LIMIT 1',(listing['id'],)).fetchone()
        if not photo:raise ValueError('This listing needs a product photo before it can be ordered')
        identifier=str(uuid4());now=local_store.now()
        total=listing['price_minor']*quantity+listing['delivery_fee_minor']
        snapshot={'title':listing['title'],'category':listing['category'],'photo_path':photo['path']}
        values={'id':identifier,'buyer_id':buyer,'seller_id':listing['seller_id'],'listing_id':listing['id'],
                'quantity':quantity,'unit_price_minor':listing['price_minor'],'delivery_fee_minor':listing['delivery_fee_minor'],'total_minor':total,
                'delivery':json.dumps(payload['delivery']),'snapshot':json.dumps(snapshot),'idempotency_key':payload['idempotency_key'],'request_hash':fingerprint,'created_at':now,'updated_at':now}
        keys=','.join(values);parameters=','.join(':'+key for key in values)
        db.execute('INSERT INTO marketplace_orders ('+keys+') VALUES ('+parameters+')',values)
        db.execute('UPDATE marketplace_listings SET available_stock=available_stock-?,version=version+1,updated_at=? WHERE id=?',(quantity,now,listing['id']))
        db.execute('INSERT INTO marketplace_order_events VALUES (?,?,?,?,?,?)',(str(uuid4()),identifier,'buyer','place','pending',now))
        return _serialize(db,db.execute('SELECT * FROM marketplace_orders WHERE id=?',(identifier,)).fetchone())


def orders(view='purchases',status=None,page=1,page_size=12):
    viewer=marketplace._viewer();field='buyer_id' if view=='purchases' else 'seller_id'
    where=field+'=?';args=[viewer]
    if status:where+=' AND status=?';args.append(status)
    with local_store.connection() as db:
        total=db.execute('SELECT COUNT(*) FROM marketplace_orders WHERE '+where,args).fetchone()[0]
        rows=db.execute('SELECT * FROM marketplace_orders WHERE '+where+' ORDER BY created_at DESC,id LIMIT ? OFFSET ?',[*args,page_size,(page-1)*page_size]).fetchall()
        return {'items':[_serialize(db,row) for row in rows],'total':total,'page':page,'has_more':page*page_size<total}


def transition(identifier,payload):
    viewer=marketplace._viewer()
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE');row=_get(db,identifier)
        if row['version']!=payload['version']:raise ValueError('Order changed. Refresh before updating its status.')
        role='buyer' if row['buyer_id']==viewer else 'seller';action=payload['action'];status=row['status']
        allowed={'buyer':{'pending':{'cancel':'cancelled'},'confirmed':{'cancel':'cancelled'}},
                 'seller':{'pending':{'confirm':'confirmed','reject':'rejected'},'confirmed':{'dispatch':'dispatched','cancel':'cancelled'},'dispatched':{'deliver':'delivered'}}}
        destination=allowed.get(role,{}).get(status,{}).get(action)
        if not destination:raise ValueError('This action is not allowed for the current order status')
        if action=='deliver' and payload.get('cod_collected') is not True:raise ValueError('Confirm that cash on delivery was collected before marking delivered')
        now=local_store.now();released=row['stock_released']
        if destination in ('cancelled','rejected') and not released:
            db.execute('UPDATE marketplace_listings SET available_stock=available_stock+?,version=version+1,updated_at=? WHERE id=?',(row['quantity'],now,row['listing_id']))
            released=1
        tracking=json.loads(row['tracking'])
        if action=='dispatch':tracking={'carrier':payload.get('carrier','').strip(),'reference':payload.get('tracking_reference','').strip()}
        payment='seller_reported_collected' if action=='deliver' else ('not_due' if destination in ('cancelled','rejected') else row['payment_status'])
        db.execute('UPDATE marketplace_orders SET status=?,payment_status=?,stock_released=?,tracking=?,version=version+1,updated_at=? WHERE id=?',(destination,payment,released,json.dumps(tracking),now,identifier))
        db.execute('INSERT INTO marketplace_order_events VALUES (?,?,?,?,?,?)',(str(uuid4()),identifier,role,action,destination,now))
        return _serialize(db,db.execute('SELECT * FROM marketplace_orders WHERE id=?',(identifier,)).fetchone())


def photo(identifier):
    with local_store.connection() as db:row=_get(db,identifier);path=json.loads(row['snapshot']).get('photo_path')
    if not path:raise LookupError('Order photo not found')
    target=local_store.file_path(path)
    if not target.is_file():raise LookupError('Order photo not found')
    return target


def summary():
    viewer=marketplace._viewer()
    with local_store.connection() as db:
        return {'purchases':db.execute('SELECT COUNT(*) FROM marketplace_orders WHERE buyer_id=?',(viewer,)).fetchone()[0],
                'sales':db.execute('SELECT COUNT(*) FROM marketplace_orders WHERE seller_id=?',(viewer,)).fetchone()[0],
                'pending_sales':db.execute("SELECT COUNT(*) FROM marketplace_orders WHERE seller_id=? AND status='pending'",(viewer,)).fetchone()[0]}
