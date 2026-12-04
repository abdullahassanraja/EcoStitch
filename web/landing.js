/* Public process explorer; illustrative only, no private project data. */
(() => {
  const tabs=Array.from(document.querySelectorAll('[data-process]'));
  const stages={upload:['01—03','START WITH WHAT YOU OWN','Your next project starts here.'],ideas:['02—03','IDEAS WITH A STARTING POINT','A new purpose for your fabric.'],pattern:['03—03','YOUR NEXT STEP, ON PAPER','Less wondering. A plan to work from.']};
  function select(tab){const key=tab.dataset.process;tabs.forEach(t=>{const active=t===tab;t.setAttribute('aria-selected',String(active));t.tabIndex=active?0:-1;document.getElementById('future-visual-'+t.dataset.process).hidden=!active;});document.getElementById('future-process-panel').setAttribute('aria-labelledby',tab.id);['future-stage-number','future-stage-label','future-stage-title'].forEach((id,index)=>document.getElementById(id).textContent=stages[key][index]);}
  tabs.forEach((tab,index)=>{tab.addEventListener('click',()=>select(tab));tab.addEventListener('keydown',event=>{let next;if(event.key==='ArrowRight'||event.key==='ArrowDown')next=(index+1)%tabs.length;else if(event.key==='ArrowLeft'||event.key==='ArrowUp')next=(index+tabs.length-1)%tabs.length;else if(event.key==='Home')next=0;else if(event.key==='End')next=tabs.length-1;else return;event.preventDefault();select(tabs[next]);tabs[next].focus();});});
})();
