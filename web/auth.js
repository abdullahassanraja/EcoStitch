/* Cookie-based authentication. Never store session secrets in browser storage. */
(() => {
  if(location.hostname==='localhost'){const url=new URL(location.href);url.hostname='127.0.0.1';location.replace(url.href);return;}
  const api=window.ECOSTITCH_API_BASE;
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
    let mode='login',busy=false,resetToken='';
    async function request(path,body,method){
      const response=await fetch(api+path,{method:method||(body?'POST':'GET'),headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(20000)});
      const data=await response.json();
      if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Could not sign in. Please retry.');
      return data;
    }
    function showMode(next){
      mode=next;dialog.dataset.mode=next;byId('auth-form').reset();byId('auth-error').textContent='';byId('auth-notice').textContent='';byId('auth-password').type='password';byId('auth-show-password').textContent='Show';
      const signup=mode==='register',forgot=mode==='forgot',reset=mode==='reset';
      byId('auth-title').textContent=signup?'Create an account':forgot?'Reset password':reset?'Choose a new password':'Sign in';
      byId('auth-name-label').hidden=!signup;byId('auth-password-help').hidden=!(signup||reset);
      byId('auth-password-label').hidden=forgot;byId('auth-password').required=!forgot;
      byId('auth-email-label').hidden=reset;byId('auth-email').required=!reset;
      byId('btn-google-auth').hidden=forgot||reset;dialog.querySelector('.auth-divider').hidden=forgot||reset;
      byId('auth-forgot').hidden=mode!=='login';
      byId('auth-password').minLength=(signup||reset)?10:1;byId('auth-password').autocomplete=(signup||reset)?'new-password':'current-password';
      byId('auth-submit').textContent=signup?'Create account':forgot?'Send reset link':reset?'Save new password':'Sign in';
      byId('auth-switch-label').textContent=(forgot||reset)?'Remember your password?':signup?'Already have an account?':'New to EcoStitch?';
      byId('auth-switch').textContent=(signup||forgot||reset)?'Sign in':'Create an account';
    }
    document.querySelectorAll('[data-auth]').forEach(button=>button.addEventListener('click',()=>{showMode(button.dataset.auth);dialog.showModal();}));
    byId('auth-close').onclick=()=>dialog.close();
    byId('auth-switch').onclick=()=>{if(!busy)showMode(mode==='login'?'register':'login');};
    byId('auth-forgot').onclick=()=>showMode('forgot');
    byId('auth-show-password').onclick=()=>{const input=byId('auth-password');input.type=input.type==='password'?'text':'password';byId('auth-show-password').textContent=input.type==='password'?'Show':'Hide';};
    byId('btn-google-auth').onclick=()=>location.assign(api+'/auth/google/start');
    byId('auth-form').addEventListener('submit',async event=>{
      event.preventDefault();if(busy)return;busy=true;byId('auth-submit').disabled=true;byId('auth-error').textContent='';
      try{
        if(mode==='forgot'){
          const result=await request('/auth/forgot-password',{email:byId('auth-email').value.trim()});byId('auth-notice').textContent=result.message;
        }else if(mode==='reset'){
          const result=await request('/auth/reset-password',{token:resetToken,new_password:byId('auth-password').value});resetToken='';showMode('login');byId('auth-notice').textContent=result.message;
        }else{await request('/auth/'+mode,{email:byId('auth-email').value.trim(),password:byId('auth-password').value,name:byId('auth-name').value.trim()});location.replace('/');}
      }
      catch(error){byId('auth-error').textContent=error.message;}
      finally{busy=false;byId('auth-submit').disabled=false;}
    });
    byId('btn-sign-out').onclick=async()=>{try{await request('/auth/logout',{});location.replace('/');}catch(error){alert(error.message);}};
    byId('btn-import-legacy').onclick=async()=>{
      const button=byId('btn-import-legacy');button.disabled=true;
      try{await request('/auth/import-local-projects',{});location.reload();}
      catch(error){byId('import-result').textContent=error.message;button.disabled=false;}
    };
    byId('onboarding-dialog').addEventListener('cancel',event=>event.preventDefault());
    byId('onboarding-signout').onclick=()=>byId('btn-sign-out').click();
    byId('onboarding-form').addEventListener('submit',async event=>{
      event.preventDefault();const button=event.submitter;button.disabled=true;byId('onboarding-error').textContent='';
      try{await request('/auth/profile',{name:byId('onboarding-name').value.trim()},'PUT');location.replace('/');}
      catch(error){byId('onboarding-error').textContent=error.message;}finally{button.disabled=false;}
    });
    async function openProfile(){
      try{
        const data=await request('/auth/me');window.EcoAuth.user=data.user;
        byId('profile-full-name').value = data.user.name;
        byId('password-settings').hidden = !data.user.has_password;
        byId('password-change-form').reset();
        byId('profile-result').textContent='';byId('password-result').textContent='';
        if(!byId('account-dialog').open)byId('account-dialog').showModal();
      }catch(error){alert(error.message);}
    }
    byId('btn-account-settings').onclick=openProfile;
    document.querySelector('[data-tab="profile"]').addEventListener('click',openProfile);
    byId('account-close').onclick=()=>byId('account-dialog').close();
    byId('account-profile-form').addEventListener('submit',async event=>{
      event.preventDefault();const button=event.submitter;button.disabled=true;byId('profile-result').textContent='';
      try {
        const {user} = await request('/auth/profile', {name: byId('profile-full-name').value.trim()}, 'PUT');
        window.EcoAuth.user = user;
        byId('account-name').textContent = user.name;
        byId('profile-full-name').value = user.name;
        byId('profile-result').textContent = 'Name updated.';
      }
      catch(error){byId('profile-result').textContent=error.message;}finally{button.disabled=false;}
    });
    byId('password-change-form').addEventListener('submit',async event=>{
      event.preventDefault();byId('password-result').textContent='';
      if(byId('password-new').value!==byId('password-confirm').value){byId('password-result').textContent='New passwords do not match.';return;}
      const button=event.submitter;button.disabled=true;
      try{await request('/auth/change-password',{current_password:byId('password-current').value,new_password:byId('password-new').value});byId('password-change-form').reset();byId('password-result').textContent='Password updated.';}
      catch(error){byId('password-result').textContent=error.message;}finally{button.disabled=false;}
    });
    const fragment=new URLSearchParams(location.hash.slice(1));
    if(fragment.has('reset-password')){
      resetToken=fragment.get('reset-password');history.replaceState({},'',location.pathname);showMode('reset');dialog.showModal();
    }else if(fragment.has('verify-email')){
      const token=fragment.get('verify-email');history.replaceState({},'',location.pathname);showMode('login');dialog.showModal();
      try{const result=await request('/auth/verify-email',{token});byId('auth-notice').textContent=result.message;}
      catch(error){byId('auth-error').textContent=error.message;}
    }
    const params=new URLSearchParams(location.search);
    if(params.has('auth_error')){
      showMode('login');dialog.showModal();
      const messages={use_password:'This email already has a password account. Sign in with your password.',invalid_state:'This sign-in link expired. Please try Google again.',google_cancelled:'Google sign-in was cancelled. You can try again.',google_failed:'Google could not complete sign-in. Check the OAuth configuration and try again.'};
      byId('auth-error').textContent=messages[params.get('auth_error')]||'Google sign-in is unavailable. Please try email and password.';
      history.replaceState({},'',location.pathname);
    }
    try{
      const response=await fetch(api+'/auth/me',{signal:AbortSignal.timeout(10000)});
      if(response.ok){const data=await response.json();window.EcoAuth.user=data.user;
        if(!data.user.profile_complete){if(mode!=='reset'){if(dialog.open)dialog.close();byId('onboarding-name').value=data.user.name;byId('onboarding-dialog').showModal();}}
        else{document.body.classList.add('signed-in');byId('account-bar').hidden=false;byId('account-name').textContent=data.user.name;byId('public-site').hidden=true;
        if(data.legacy_projects_available)byId('legacy-import').hidden=false;
        document.dispatchEvent(new CustomEvent('eco:authenticated',{detail:{user:data.user}}));
        }
      }
    }catch(_){/* Public landing remains usable when the backend is unavailable. */}
    finally{document.body.classList.remove('auth-pending');}
    try{const config=await request('/auth/config');if(!config.google_enabled){byId('btn-google-auth').disabled=true;byId('btn-google-auth').title='Google sign-in is not configured yet';}}catch(_){}
  });
})();
