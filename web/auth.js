/* Cookie-based authentication. Never store session secrets in browser storage. */
(() => {
  if(location.hostname==='localhost'){const url=new URL(location.href);url.hostname='127.0.0.1';location.replace(url.href);return;}
  const api=`${location.protocol}//${location.hostname}:8000`;
  const originalFetch=window.fetch.bind(window);
  window.fetch=(input,options={})=>{
    const url=new URL(typeof input==='string'?input:input.url,location.href);
    if(url.origin===api)return originalFetch(input,{...options,credentials:'include'}).then(response=>{
      if(response.status===401&&document.body.classList.contains('signed-in'))location.reload();
      return response;
    });
    return originalFetch(input,options);
  };
  window.EcoAuth={api};
  document.addEventListener('DOMContentLoaded',async()=>{
    const byId=id=>document.getElementById(id),dialog=byId('auth-dialog');
    let mode='login',busy=false;
    async function request(path,body){
      const response=await fetch(api+path,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(20000)});
      const data=await response.json();
      if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Could not sign in. Please retry.');
      return data;
    }
    function showMode(next){
      mode=next;byId('auth-form').reset();byId('auth-error').textContent='';byId('auth-password').type='password';byId('auth-show-password').textContent='Show';
      const signup=mode==='register';
      byId('auth-title').textContent=signup?'A fresh beginning.':'Welcome back.';
      byId('auth-description').textContent=signup?'Create your personal workspace. Make less waste and more possibilities.':'Sign in to your own little corner of circular fashion.';
      byId('auth-name-label').hidden=!signup;byId('auth-password-help').hidden=!signup;
      byId('auth-password').minLength=signup?10:1;byId('auth-password').autocomplete=signup?'new-password':'current-password';
      byId('auth-submit').replaceChildren(document.createTextNode(signup?'Create my account':'Sign in'));const arrow=document.createElement('span');arrow.textContent='↗';byId('auth-submit').append(arrow);
      byId('auth-switch-label').textContent=signup?'Already part of the change?':'New to EcoStitch?';
      byId('auth-switch').textContent=signup?'Sign in':'Create an account';
    }
    document.querySelectorAll('[data-auth]').forEach(button=>button.addEventListener('click',()=>{showMode(button.dataset.auth);dialog.showModal();}));
    byId('auth-close').onclick=()=>dialog.close();
    byId('auth-switch').onclick=()=>{if(!busy)showMode(mode==='login'?'register':'login');};
    byId('auth-show-password').onclick=()=>{const input=byId('auth-password');input.type=input.type==='password'?'text':'password';byId('auth-show-password').textContent=input.type==='password'?'Show':'Hide';};
    byId('btn-google-auth').onclick=()=>location.assign(api+'/auth/google/start');
    byId('auth-form').addEventListener('submit',async event=>{
      event.preventDefault();if(busy)return;busy=true;byId('auth-submit').disabled=true;byId('auth-error').textContent='';
      try{await request('/auth/'+mode,{email:byId('auth-email').value.trim(),password:byId('auth-password').value,name:byId('auth-name').value.trim()});location.replace('/');}
      catch(error){byId('auth-error').textContent=error.message;}
      finally{busy=false;byId('auth-submit').disabled=false;}
    });
    byId('btn-sign-out').onclick=async()=>{try{await request('/auth/logout',{});location.replace('/');}catch(error){alert(error.message);}};
    byId('btn-import-legacy').onclick=async()=>{
      const button=byId('btn-import-legacy');button.disabled=true;
      try{await request('/auth/import-local-projects',{});location.reload();}
      catch(error){byId('import-result').textContent=error.message;button.disabled=false;}
    };
    const params=new URLSearchParams(location.search);
    if(params.has('auth_error')){
      showMode('login');dialog.showModal();
      const messages={use_password:'This email already has a password account. Sign in with your password.',invalid_state:'This sign-in link expired. Please try Google again.',google_cancelled:'Google sign-in was cancelled. You can try again.',google_failed:'Google could not complete sign-in. Check the OAuth configuration and try again.'};
      byId('auth-error').textContent=messages[params.get('auth_error')]||'Google sign-in is unavailable. Please try email and password.';
      history.replaceState({},'',location.pathname);
    }
    try{
      const response=await fetch(api+'/auth/me',{signal:AbortSignal.timeout(10000)});
      if(response.ok){const data=await response.json();document.body.classList.add('signed-in');byId('account-bar').hidden=false;byId('account-name').textContent=data.user.name;byId('public-site').hidden=true;
        if(data.legacy_projects_available)byId('legacy-import').hidden=false;
        document.dispatchEvent(new CustomEvent('eco:authenticated',{detail:{user:data.user}}));
      }
    }catch(_){/* Public landing remains usable when the backend is unavailable. */}
    finally{document.body.classList.remove('auth-pending');}
    try{const config=await request('/auth/config');if(!config.google_enabled){byId('btn-google-auth').disabled=true;byId('btn-google-auth').title='Google sign-in is not configured yet';}}catch(_){}
  });
})();
