/* Appearance preferences contain no account secrets or project data. */
(() => {
  const root=document.documentElement,system=matchMedia('(prefers-color-scheme: dark)');let owner=null;
  const saved=key=>{try{return localStorage.getItem(key);}catch{return null;}};
  function apply(value){const theme=['light','dark'].includes(value)?value:system.matches?'dark':'light';root.dataset.workspaceTheme=theme;const b=document.getElementById('theme-toggle');if(b){b.textContent=theme==='dark'?'☀':'☾';const label=theme==='dark'?'Switch to light theme':'Switch to dark theme';b.setAttribute('aria-label',label);b.title=label;b.setAttribute('aria-pressed',String(theme==='dark'));}}
  apply(saved('ecostitch-appearance'));
  document.addEventListener('eco:authenticated',event=>{owner=event.detail?.user?.id||null;apply(saved(owner?'ecostitch-appearance-'+owner:'ecostitch-appearance'));});
  document.addEventListener('DOMContentLoaded',()=>{apply(root.dataset.workspaceTheme);document.getElementById('theme-toggle')?.addEventListener('click',()=>{const next=root.dataset.workspaceTheme==='dark'?'light':'dark';try{localStorage.setItem('ecostitch-appearance',next);if(owner)localStorage.setItem('ecostitch-appearance-'+owner,next);}catch{}apply(next);});});
  system.addEventListener('change',()=>{if(!saved(owner?'ecostitch-appearance-'+owner:'ecostitch-appearance'))apply(null);});
})();
