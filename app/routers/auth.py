"""Email/password and Google authorization-code authentication."""
import base64
import hashlib
import os
import secrets
import time
from urllib.parse import urlencode
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
import httpx
from app.services import auth_service as auth, local_store

router=APIRouter(prefix='/auth',tags=['Authentication'])


def frontend():return os.getenv('FRONTEND_URL','http://127.0.0.1:8080').rstrip('/')
def callback():return os.getenv('GOOGLE_REDIRECT_URI','http://127.0.0.1:8000/auth/google/callback')
def configured():return bool(os.getenv('GOOGLE_CLIENT_ID','').strip() and os.getenv('GOOGLE_CLIENT_SECRET','').strip())
def token_of(request):return request.headers.get('authorization','').removeprefix('Bearer ') if request.headers.get('authorization','').startswith('Bearer ') else request.cookies.get(auth.COOKIE)

def cookie(response,token):
    response.set_cookie(auth.COOKIE,token,max_age=auth.SESSION_SECONDS,httponly=True,
        secure=os.getenv('COOKIE_SECURE','false').lower()=='true',samesite='lax',path='/')


def limited(request,email=''):
    if not auth.throttle((request.client.host if request.client else 'unknown')+':'+email.lower()):
        raise HTTPException(429,'Too many attempts. Please try again in 10 minutes.')


class Credentials(BaseModel):
    email:str=Field(max_length=254)
    password:str=Field(min_length=1,max_length=128)
    name:str=Field(default='',max_length=80)


@router.get('/config')
def config():return {'google_enabled':configured(),'google_client_id':os.getenv('GOOGLE_CLIENT_ID','') if configured() else '', 'minimum_password_length':10}


@router.post('/register',status_code=201)
def register(payload:Credentials,request:Request,response:Response):
    limited(request,payload.email)
    try:user=auth.register(payload.email,payload.password,payload.name)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    token=auth.issue_session(user['id']);cookie(response,token)
    return {'user':user,**({'session_token':token} if request.headers.get('x-ecostitch-client')=='native' else {})}


@router.post('/login')
def login(payload:Credentials,request:Request,response:Response):
    limited(request,payload.email)
    try:email=auth.email_address(payload.email)
    except ValueError:raise HTTPException(401,'Email or password is incorrect')
    with local_store.connection() as db:
        row=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if not auth.verify_password(payload.password,row['password_hash'] if row else None):
        raise HTTPException(401,'Email or password is incorrect')
    user=auth.public_user(row);token=auth.issue_session(user['id']);cookie(response,token)
    return {'user':user,**({'session_token':token} if request.headers.get('x-ecostitch-client')=='native' else {})}


@router.get('/me')
def me(request:Request):
    user=auth.session_user(token_of(request))
    if not user:raise HTTPException(401,'Sign in to continue')
    with local_store.connection() as db:
        first=db.execute('SELECT id FROM users ORDER BY created_at,id LIMIT 1').fetchone()
        legacy=db.execute("SELECT COUNT(*) FROM garments WHERE json_extract(document,'$.user_id')='local'").fetchone()[0]
    return {'user':user,'legacy_projects_available':legacy if first and first['id']==user['id'] else 0}


@router.post('/logout')
def logout(request:Request,response:Response):
    auth.revoke(token_of(request));response.delete_cookie(auth.COOKIE,path='/')
    return {'status':'signed_out'}


@router.post('/import-local-projects')
def import_projects(request:Request):
    user=auth.session_user(token_of(request))
    if not user:raise HTTPException(401,'Sign in to continue')
    try:return {'imported':auth.import_legacy(user['id'])}
    except ValueError as exc:raise HTTPException(403,str(exc)) from exc


@router.get('/google/start')
def google_start():
    if not configured():raise HTTPException(503,'Google sign-in is not configured yet')
    state=secrets.token_urlsafe(32);binding=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    with local_store.connection() as db:
        db.execute('DELETE FROM oauth_states WHERE expires_at<=?',(int(time.time()),))
        db.execute('INSERT INTO oauth_states VALUES (?,?,?,?)',(auth.digest(state),auth.digest(binding),verifier,int(time.time())+600))
    query=urlencode({'client_id':os.getenv('GOOGLE_CLIENT_ID'),'redirect_uri':callback(),
        'response_type':'code','scope':'openid email profile','state':state,
        'code_challenge':challenge,'code_challenge_method':'S256','prompt':'select_account'})
    response=RedirectResponse('https://accounts.google.com/o/oauth2/v2/auth?'+query,status_code=302)
    response.set_cookie('ecostitch_oauth',binding,max_age=600,httponly=True,
        secure=os.getenv('COOKIE_SECURE','false').lower()=='true',samesite='lax',path='/auth/google')
    return response


@router.get('/google/callback')
def google_callback(request:Request,state:str='',code:str='',error:str=''):
    def fail(message):
        r=RedirectResponse(frontend()+'/?auth_error='+message,status_code=302)
        r.delete_cookie('ecostitch_oauth',path='/auth/google');return r
    if not configured():return fail('google_unavailable')
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM oauth_states WHERE state_hash=?',(auth.digest(state),)).fetchone()
        if not row or row['expires_at']<=int(time.time()) or not secrets.compare_digest(row['binding_hash'],auth.digest(request.cookies.get('ecostitch_oauth',''))):
            return fail('invalid_state')
        db.execute('DELETE FROM oauth_states WHERE state_hash=?',(auth.digest(state),))
    if error or not code:return fail('google_cancelled')
    try:
        with httpx.Client(timeout=15) as client:
            result=client.post('https://oauth2.googleapis.com/token',data={'code':code,'client_id':os.getenv('GOOGLE_CLIENT_ID'),
                'client_secret':os.getenv('GOOGLE_CLIENT_SECRET'),'redirect_uri':callback(),'grant_type':'authorization_code','code_verifier':row['verifier']})
            result.raise_for_status();tokens=result.json()
        from google.oauth2.id_token import verify_oauth2_token
        from google.auth.transport.requests import Request as GoogleRequest
        info=verify_oauth2_token(tokens['id_token'],GoogleRequest(),os.getenv('GOOGLE_CLIENT_ID'))
        if not info.get('email_verified') or not info.get('sub'):return fail('unverified_email')
        email=auth.email_address(info['email'])
        with local_store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            existing=db.execute('SELECT * FROM users WHERE google_sub=?',(info['sub'],)).fetchone()
            if not existing:
                # Explicit account linking is required for an existing password account.
                if db.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone():return fail('use_password')
                identifier=secrets.token_hex(16)
                db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',(identifier,email,str(info.get('name') or email.split('@')[0])[:80],None,info['sub'],local_store.now()))
            else:identifier=existing['id']
        response=RedirectResponse(frontend()+'/?signed_in=1',status_code=302)
        cookie(response,auth.issue_session(identifier));response.delete_cookie('ecostitch_oauth',path='/auth/google')
        return response
    except Exception:
        # Never log OAuth tokens, client secrets or provider response bodies.
        return fail('google_failed')


class GoogleCredential(BaseModel):
    id_token:str=Field(min_length=20,max_length=12000)


@router.post('/google/token')
def google_native(payload:GoogleCredential,request:Request,response:Response):
    limited(request)
    if not configured():raise HTTPException(503,'Google sign-in is not configured')
    try:
        from google.oauth2.id_token import verify_oauth2_token
        from google.auth.transport.requests import Request as GoogleRequest
        info=verify_oauth2_token(payload.id_token,GoogleRequest(),os.getenv('GOOGLE_CLIENT_ID'))
    except Exception:raise HTTPException(401,'Google identity could not be verified')
    if not info.get('email_verified') or not info.get('sub'):raise HTTPException(401,'Use a verified Google email')
    email=auth.email_address(info['email'])
    with local_store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM users WHERE google_sub=?',(info['sub'],)).fetchone()
        if row:user=auth.public_user(row)
        else:
            if db.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone():raise HTTPException(409,'Use your password to sign into this existing account')
            identifier=secrets.token_hex(16);name=str(info.get('name') or email.split('@')[0])[:80]
            db.execute('INSERT INTO users VALUES (?,?,?,?,?,?)',(identifier,email,name,None,info['sub'],local_store.now()))
            user={'id':identifier,'email':email,'name':name}
    token=auth.issue_session(user['id']);cookie(response,token)
    return {'user':user,**({'session_token':token} if request.headers.get('x-ecostitch-client')=='native' else {})}
