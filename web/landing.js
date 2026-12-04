/* Public process explorer; illustrative only, no private project data. */
(() => {
  const tabs=Array.from(document.querySelectorAll('[data-process]'));
  const stages={upload:['01—03','START WITH WHAT YOU OWN','Your next project starts here.'],ideas:['02—03','IDEAS WITH A STARTING POINT','A new purpose for your fabric.'],pattern:['03—03','YOUR NEXT STEP, ON PAPER','Less wondering. A plan to work from.']};
  function select(tab){const key=tab.dataset.process;tabs.forEach(t=>{const active=t===tab;t.setAttribute('aria-selected',String(active));t.tabIndex=active?0:-1;document.getElementById('future-visual-'+t.dataset.process).hidden=!active;});document.getElementById('future-process-panel').setAttribute('aria-labelledby',tab.id);['future-stage-number','future-stage-label','future-stage-title'].forEach((id,index)=>document.getElementById(id).textContent=stages[key][index]);}
  tabs.forEach((tab,index)=>{tab.addEventListener('click',()=>select(tab));tab.addEventListener('keydown',event=>{let next;if(event.key==='ArrowRight'||event.key==='ArrowDown')next=(index+1)%tabs.length;else if(event.key==='ArrowLeft'||event.key==='ArrowUp')next=(index+tabs.length-1)%tabs.length;else if(event.key==='Home')next=0;else if(event.key==='End')next=tabs.length-1;else return;event.preventDefault();select(tabs[next]);tabs[next].focus();});});
})();

/* Motion is progressive enhancement; normal scrolling remains under user control. */
(() => {
  const root=document.getElementById('public-site');if(!root)return;
  const preference=matchMedia('(prefers-reduced-motion: reduce)');
  let observer=null;
  const revealTargets=Array.from(root.querySelectorAll('.future-section-top,.future-impact-heading,.future-stats article,.future-source,.future-process-copy,.future-workbench,.future-market-photo,.future-market-copy,.future-questions>div,.future-final-content,.future-final-bottom,.future-footer>div,.future-footer nav'));
  function configure(){
    observer?.disconnect();
    if(preference.matches||!('IntersectionObserver' in window)){root.classList.remove('landing-motion');revealTargets.forEach(el=>el.classList.remove('motion-reveal'));return;}
    root.classList.add('landing-motion');
    observer=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting){entry.target.classList.add('motion-visible');observer.unobserve(entry.target);}}},{threshold:.08,rootMargin:'0px 0px -24px 0px'});
    revealTargets.forEach((el,index)=>{el.classList.add('motion-reveal');el.style.setProperty('--reveal-delay',((index%3)*75)+'ms');observer.observe(el);});
  }
  configure();preference.addEventListener('change',configure);
  root.addEventListener('click',event=>{
    const link=event.target.closest('a[href^="#"]');if(!link)return;
    const id=link.getAttribute('href').slice(1),target=id?document.getElementById(id):root;if(!target)return;
    event.preventDefault();target.scrollIntoView({behavior:preference.matches?'instant':'smooth',block:'start'});
    history.replaceState(null,'',id?'#'+id:location.pathname+location.search);
  });
})();
