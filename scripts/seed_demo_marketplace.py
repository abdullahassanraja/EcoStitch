"""Explicit, idempotent local sample catalogue. Never runs at app startup."""
import argparse
import base64
import json
import secrets
import sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.config import settings  # Load normal local configuration.
from app.services import auth_service, local_store, marketplace

ITEMS=[
    ('ayesha','Ayesha — Demo Wardrobe','Classic denim jacket (Demo)','denim-jacket.jpg','Clothing',180000,'Light-wash denim with classic button fastening and chest pockets. A thrift-style outfit idea.',
     'NikosLikomitros','https://commons.wikimedia.org/wiki/File:Jean_jacket.jpg','CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/'),
    ('hamza','Hamza — Demo Finds','Red button cardigan (Demo)','cardigan.jpg','Clothing',120000,'A bright red cardigan with a collared neckline and ribbed knit texture. A second-hand wardrobe example.',
     'Rovdyr','https://commons.wikimedia.org/wiki/File:Cardigan,_sweater.JPG','CC BY 2.5','https://creativecommons.org/licenses/by/2.5/'),
    ('sana','Sana — Demo Studio','Everyday printed tote (Demo)','tote-bag.jpg','Bag',85000,'A black fabric tote with long handles and a butterfly print, shown in a real maker photograph.',
     'Aminwa 21','https://commons.wikimedia.org/wiki/File:Tote_bag-making_17.jpg','CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'),
]


def seed():
    credentials_path=ROOT/'docs/runtime/demo-marketplace-accounts.json'
    credentials_path.parent.mkdir(parents=True,exist_ok=True)
    credentials=json.loads(credentials_path.read_text()) if credentials_path.exists() else []
    created=0
    for slug,name,title,photo,category,price,description,author,source,license_name,license_url in ITEMS:
        email=slug+'.demo@ecostitch.example'
        with local_store.connection() as db:
            row=db.execute('SELECT id,name FROM users WHERE email=?',(email,)).fetchone()
        if row:
            if row['name']!=name:raise RuntimeError('Reserved demo email belongs to another account; refusing to modify it')
            user_id=row['id']
        else:
            password=secrets.token_urlsafe(20)
            user=auth_service.register(email,password,name);user_id=user['id']
            credentials.append({'name':name,'email':email,'password':password})
            credentials_path.write_text(json.dumps(credentials,indent=2),encoding='utf-8')
        identifier=str(uuid5(NAMESPACE_URL,'ecostitch-local-demo/'+slug+'/'+photo))
        with local_store.connection() as db:
            existing=db.execute('SELECT seller_id FROM marketplace_listings WHERE id=?',(identifier,)).fetchone()
        if existing:
            if existing['seller_id']!=user_id:raise RuntimeError('Demo listing identifier collision')
            continue  # Preserve seller edits, moderation and stock reserved by orders.
        payload={'title':title,'description':description+'\n\nDEMO LISTING: Sample price and inventory for local order testing only; no physical item is offered. The photo is real, but thrift provenance and actual condition are not verified.\n\nPhoto: '+author+' — '+source+'\nLicense: '+license_name+' — '+license_url+'\nMarketplace copy resized and EXIF removed.',
                 'category':category,'price_minor':price,'available_stock':2,'delivery_fee_minor':15000,'status':'published',
                 'images':[base64.b64encode((ROOT/'assets/sample_catalog'/photo).read_bytes()).decode()]}
        token=auth_service.actor.set(user_id)
        try:marketplace.save(payload,identifier)
        finally:auth_service.actor.reset(token)
        created+=1
    print('Demo listings added:',created)
    print('Private demo login details:',credentials_path)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true',help='Create the three local demo sellers/listings')
    args=parser.parse_args()
    if not args.apply:parser.error('Pass --apply to add sample records to the configured local database')
    seed()
