"""Local accounts, hashed opaque sessions, and request-scoped ownership."""
import hashlib
import hmac
import secrets
import time
import json
import re
import os
from contextvars import ContextVar
from uuid import uuid4
from app.services import local_store

actor = ContextVar('ecostitch_actor', default=None)
COOKIE=os.getenv('ECOSTITCH_SESSION_COOKIE','ecostitch_session')
OAUTH_COOKIE=os.getenv('ECOSTITCH_OAUTH_COOKIE','ecostitch_oauth')
SESSION_SECONDS=7*24*3600


def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY,email TEXT NOT NULL UNIQUE,name TEXT NOT NULL,password_hash TEXT,google_sub TEXT UNIQUE,created_at TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),expires_at INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS oauth_states (state_hash TEXT PRIMARY KEY,binding_hash TEXT NOT NULL,verifier TEXT NOT NULL,expires_at INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS auth_attempts (key TEXT PRIMARY KEY,count INTEGER NOT NULL,expires_at INTEGER NOT NULL)')
    db.execute("CREATE TABLE IF NOT EXISTS user_profiles (user_id TEXT PRIMARY KEY REFERENCES users(id),email_verified INTEGER NOT NULL DEFAULT 0,profile_complete INTEGER NOT NULL DEFAULT 1,preferences TEXT NOT NULL DEFAULT '{}')")
    db.execute("INSERT OR IGNORE INTO user_profiles (user_id,email_verified,profile_complete) SELECT id,CASE WHEN google_sub IS NOT NULL THEN 1 ELSE 0 END,CASE WHEN google_sub IS NOT NULL THEN 0 ELSE 1 END FROM users")
    db.execute('CREATE TABLE IF NOT EXISTS account_tokens (token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),purpose TEXT NOT NULL,expires_at INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS asset_owners (path TEXT PRIMARY KEY,user_id TEXT NOT NULL)')


def digest(value):return hashlib.sha256(value.encode()).hexdigest()


def email_address(value):
    value=value.strip().lower()
    if len(value)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value):
        raise ValueError('Enter a valid email address')
    return value


def hash_password(password):
    if len(password)<10 or len(password)>128:
        raise ValueError('Use a password between 10 and 128 characters')
    salt=secrets.token_hex(16)
    key=hashlib.pbkdf2_hmac('sha256',password.encode(),salt.encode(),600000).hex()
    return 'pbkdf2_sha256$600000$'+salt+'$'+key


def verify_password(password,stored):
    if not stored:
        # Equal-cost work also for nonexistent/passwordless accounts.
        hashlib.pbkdf2_hmac('sha256',password.encode(),b'ecostitch-missing',600000)
        return False
    _,iterations,salt,key=stored.split('$')
    result=hashlib.pbkdf2_hmac('sha256',password.encode(),salt.encode(),int(iterations)).hex()
    return hmac.compare_digest(result,key)


USER_SELECT="SELECT u.*,p.email_verified,p.profile_complete,p.preferences FROM users u LEFT JOIN user_profiles p ON p.user_id=u.id"
DEFAULT_PREFERENCES={'units':'cm','fabric_reserve':10}


def public_user(row):
    keys=row.keys()
    google=bool(row['google_sub']) if 'google_sub' in keys else False
    preferences=json.loads(row['preferences'] or '{}') if 'preferences' in keys else {}
    return {'id':row['id'],'email':row['email'],'name':row['name'],
            'email_verified':bool(row['email_verified']) if 'email_verified' in keys else google,
            'profile_complete':bool(row['profile_complete']) if 'profile_complete' in keys else not google,
            'has_password':bool(row['password_hash']) if 'password_hash' in keys else True,
            'provider':'google' if google else 'email',
            'preferences':{**DEFAULT_PREFERENCES,**preferences}}


def get_user(identifier):
    with local_store.connection() as db:
        row=db.execute(USER_SELECT+' WHERE u.id=?',(identifier,)).fetchone()
    return public_user(row) if row else None


def register(email,password,name):
    email=email_address(email);password_hash=hash_password(password)
    name=name.strip()[:80] or email.split('@')[0]
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone():
            raise ValueError('An account with this email already exists. Sign in instead.')
        identifier=str(uuid4())
        db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',(identifier,email,name,password_hash,None,local_store.now()))
    return get_user(identifier)


def issue_session(user_id):
    token=secrets.token_urlsafe(40)
    with local_store.connection() as db:
        db.execute('DELETE FROM sessions WHERE expires_at<=?',(int(time.time()),))
        db.execute('INSERT INTO sessions VALUES (?,?,?)',(digest(token),user_id,int(time.time())+SESSION_SECONDS))
    return token


def session_user(token):
    if not token or len(token)>256:return None
    with local_store.connection() as db:
        row=db.execute('SELECT u.*,p.email_verified,p.profile_complete,p.preferences FROM sessions s JOIN users u ON u.id=s.user_id LEFT JOIN user_profiles p ON p.user_id=u.id WHERE s.token_hash=? AND s.expires_at>?',(digest(token),int(time.time()))).fetchone()
    return public_user(row) if row else None


def revoke(token):
    with local_store.connection() as db:db.execute('DELETE FROM sessions WHERE token_hash=?',(digest(token or ''),))


def throttle(key):
    key=digest(key);now=int(time.time())
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM auth_attempts WHERE key=?',(key,)).fetchone()
        if row and row['expires_at']>now and row['count']>=12:return False
        count=row['count']+1 if row and row['expires_at']>now else 1
        expiry=row['expires_at'] if row and row['expires_at']>now else now+600
        db.execute('INSERT OR REPLACE INTO auth_attempts VALUES (?,?,?)',(key,count,expiry))
    return True


def visible(garment):
    return garment is not None and (actor.get() is None or garment.get('user_id')==actor.get())


def may_read_file(path):
    user=actor.get()
    if user is None:return True
    with local_store.connection() as db:
        row=db.execute('SELECT user_id FROM asset_owners WHERE path=?',(path,)).fetchone()
        if row:return row['user_id']==user
        # Covers pre-authentication project files after explicit legacy import.
        for row in db.execute('SELECT document FROM garments'):
            garment=json.loads(row['document'])
            if garment.get('user_id')==user and any(v==path for v in garment.values() if isinstance(v,str)):
                return True
    return False


def import_legacy(user):
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        first=db.execute('SELECT id FROM users ORDER BY created_at,id LIMIT 1').fetchone()
        if not first or first['id']!=user:raise ValueError('Only the first local account can import legacy projects')
        count=0
        for row in db.execute('SELECT id,document FROM garments').fetchall():
            g=json.loads(row['document'])
            if g.get('user_id')!='local':continue
            g['user_id']=user
            db.execute('UPDATE garments SET document=? WHERE id=?',(json.dumps(g),row['id']))
            for value in g.values():
                if isinstance(value,str):
                    try:
                        target=local_store.file_path(value)
                        if target.is_file():
                            db.execute('INSERT OR REPLACE INTO asset_owners VALUES (?,?)',(str(target.relative_to(local_store.data_dir()/'files')).replace(chr(92),'/'),user))
                    except (ValueError,OSError):pass
            count+=1
    return count



def update_profile(identifier,name,preferences=None):
    name=' '.join(name.split())
    if not 2<=len(name)<=80 or any(ord(char)<32 for char in name):
        raise ValueError('Enter your full name (2-80 characters)')
    if preferences is not None:
        if preferences.get('units') not in ('cm','in') or preferences.get('fabric_reserve') not in (0,10,15,20,30,50):
            raise ValueError('Choose valid units and fabric reserve')
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('SELECT 1 FROM users WHERE id=?',(identifier,)).fetchone():raise ValueError('Account not found')
        db.execute('UPDATE users SET name=? WHERE id=?',(name,identifier))
        db.execute('UPDATE user_profiles SET profile_complete=1 WHERE user_id=?',(identifier,))
        if preferences is not None:
            db.execute('UPDATE user_profiles SET preferences=? WHERE user_id=?',(json.dumps(preferences),identifier))
    return get_user(identifier)


def change_password(identifier,current_password,new_password):
    with local_store.connection() as db:
        row=db.execute('SELECT password_hash FROM users WHERE id=?',(identifier,)).fetchone()
    if not row or not row['password_hash']:raise ValueError('This account signs in with Google. Manage its password in your Google Account.')
    if not verify_password(current_password,row['password_hash']):raise ValueError('Current password is incorrect')
    if verify_password(new_password,row['password_hash']):raise ValueError('Choose a different new password')
    hashed=hash_password(new_password)
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        # Recheck the hash so concurrent password changes cannot overwrite one another.
        changed=db.execute('UPDATE users SET password_hash=? WHERE id=? AND password_hash=?',(hashed,identifier,row['password_hash']))
        if changed.rowcount!=1:raise ValueError('Password changed. Sign in again and retry.')
        db.execute('DELETE FROM sessions WHERE user_id=?',(identifier,))
        db.execute("DELETE FROM account_tokens WHERE user_id=? AND purpose='reset'",(identifier,))


def create_account_token(identifier,purpose):
    if purpose not in ('reset','verify'):raise ValueError('Invalid token purpose')
    token=secrets.token_urlsafe(40)
    with local_store.connection() as db:
        db.execute('DELETE FROM account_tokens WHERE expires_at<=?',(int(time.time()),))
        db.execute('INSERT INTO account_tokens VALUES (?,?,?,?)',(digest(token),identifier,purpose,int(time.time())+(1800 if purpose=='reset' else 86400)))
    return token


def consume_account_token(token,purpose,new_password=None):
    if not token or len(token)>256:raise ValueError('This link is invalid or expired. Request a new one.')
    hashed=hash_password(new_password) if purpose=='reset' else None
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM account_tokens WHERE token_hash=? AND purpose=? AND expires_at>?',(digest(token),purpose,int(time.time()))).fetchone()
        if not row:raise ValueError('This link is invalid or expired. Request a new one.')
        if purpose=='reset':
            changed=db.execute('UPDATE users SET password_hash=? WHERE id=? AND password_hash IS NOT NULL',(hashed,row['user_id']))
            if changed.rowcount!=1:raise ValueError('Use Google to sign in to this account')
            db.execute('DELETE FROM sessions WHERE user_id=?',(row['user_id'],))
            db.execute('UPDATE user_profiles SET email_verified=1 WHERE user_id=?',(row['user_id'],))
        else:db.execute('UPDATE user_profiles SET email_verified=1 WHERE user_id=?',(row['user_id'],))
        db.execute('DELETE FROM account_tokens WHERE user_id=? AND purpose=?',(row['user_id'],purpose))
    return row['user_id']
