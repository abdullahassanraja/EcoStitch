"""TLS SMTP delivery; recovery secrets are never returned to the caller or logged."""
import os
import smtplib
import ssl
from email.message import EmailMessage
from app.services import auth_service,local_store


def configured():
    return all(os.getenv(key,'').strip() for key in ('SMTP_HOST','SMTP_USERNAME','SMTP_PASSWORD','SMTP_FROM_EMAIL'))


def send_account_link(user,purpose):
    if not configured():return 'not_configured'
    token=auth_service.create_account_token(user['id'],purpose)
    action='reset-password' if purpose=='reset' else 'verify-email'
    url=os.getenv('FRONTEND_URL','http://127.0.0.1:8080').rstrip('/')+'/#'+action+'='+token
    msg=EmailMessage()
    msg['From']=os.getenv('SMTP_FROM_NAME','EcoStitch')+' <'+os.getenv('SMTP_FROM_EMAIL','')+'>'
    msg['To']=user['email']
    msg['Subject']='Reset your EcoStitch password' if purpose=='reset' else 'Verify your EcoStitch email'
    expiry='30 minutes' if purpose=='reset' else '24 hours'
    msg.set_content('Hello '+user['name']+',\n\n'+('Choose a new password' if purpose=='reset' else 'Confirm your email address')+':\n'+url+'\n\nThis one-use link expires in '+expiry+'. If you did not request it, you can ignore this email.\n\nEcoStitch')
    try:
        host=os.getenv('SMTP_HOST');port=int(os.getenv('SMTP_PORT','587'))
        secure=port==465
        transport=smtplib.SMTP_SSL(host,port,timeout=12,context=ssl.create_default_context()) if secure else smtplib.SMTP(host,port,timeout=12)
        with transport as smtp:
            if not secure:
                if os.getenv('SMTP_STARTTLS','true').lower()!='true':raise ValueError('SMTP must use TLS')
                smtp.starttls(context=ssl.create_default_context())
            password=os.getenv('SMTP_PASSWORD','')
            if host=='smtp.gmail.com':password=password.replace(' ','')
            smtp.login(os.getenv('SMTP_USERNAME'),password)
            smtp.send_message(msg)
        return 'sent'
    except Exception:
        with local_store.connection() as db:db.execute('DELETE FROM account_tokens WHERE token_hash=?',(auth_service.digest(token),))
        return 'failed'
