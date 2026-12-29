/* Open the selected feature after the existing sign-in or registration flow. */
(() => {
  const key = 'ecostitch-landing-destination';
  const launches = new Map([
    ['upcycle', '#btn-start-transformation'],
    ['tryOn', '#workspace-navigation [data-tab="try-on"]'],
    ['market', '#btn-open-marketplace']
  ]);

  document.querySelectorAll('#public-site [data-auth]').forEach(button => {
    button.addEventListener('click', () => {
      try {
        const destination = button.dataset.launch;
        if (launches.has(destination)) sessionStorage.setItem(key, destination);
        else sessionStorage.removeItem(key);
      } catch {
        // Sign-in remains available when browser storage is disabled.
      }
    });
  });

  document.addEventListener('eco:authenticated', () => {
    let destination;
    try {
      destination = sessionStorage.getItem(key);
      sessionStorage.removeItem(key);
    } catch {
      return;
    }
    const selector = launches.get(destination);
    if (!selector) return;
    queueMicrotask(() => {
      const button = document.querySelector(selector);
      if (!button || button.getClientRects().length === 0 && !button.closest('#workspace-navigation')) return;
      document.getElementById('flash-skip-btn')?.click();
      button.click();
    });
  });
})();

/* Public process explorer; illustrative only, no private project data. */
(() => {
  const tabs=Array.from(document.querySelectorAll('[data-process]'));
  function select(tab) {
    tabs.forEach(choice => {
      const active = choice === tab;
      choice.setAttribute('aria-selected', String(active));
      choice.tabIndex = active ? 0 : -1;
      document.getElementById('future-visual-' + choice.dataset.process).hidden = !active;
    });
    document.getElementById('future-process-panel').setAttribute('aria-labelledby', tab.id);
  }
  tabs.forEach((tab,index)=>{tab.addEventListener('click',()=>select(tab));tab.addEventListener('keydown',event=>{let next;if(event.key==='ArrowRight'||event.key==='ArrowDown')next=(index+1)%tabs.length;else if(event.key==='ArrowLeft'||event.key==='ArrowUp')next=(index+tabs.length-1)%tabs.length;else if(event.key==='Home')next=0;else if(event.key==='End')next=tabs.length-1;else return;event.preventDefault();select(tabs[next]);tabs[next].focus();});});
})();
