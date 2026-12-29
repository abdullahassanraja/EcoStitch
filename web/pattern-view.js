/* Illustrative templates only. Cutting stock stays in EcoPanels and the backend. */
(() => {
  const NS='http://www.w3.org/2000/svg', el=id=>document.getElementById(id);
  const svg=el('pattern-preview'),tooltip=el('pattern-tooltip'),info=el('pattern-selection');
  let value=null,version=0,selected=null,zoom=1;
  const node=(name,attrs={},text)=>{const n=document.createElementNS(NS,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n;};
  function description(panel){
    const inches=el('unit-in-btn').classList.contains('active'),factor=inches?2.54:1,unit=inches?'in':'cm';
    const d=panel.dimensions_cm;
    const mode={quick:'Estimated size scale',accurate:'Calibrated planar scale',manual:'Manual scale',standard_size_fallback:'Standard-size fallback'}[panel.measurement_mode]||'Estimated scale';
    const source=s=>s.includes('aspect_ratio_fallback')?'V0 proportion fallback':s.includes('fallback')||s==='V0_standard_size'?'size template':s.startsWith('confirmed')?'reviewed measurement':'template proportion';
    return `${panel.id} · ${panel.name}\n${(d.width/factor).toFixed(1)} × ${(d.height/factor).toFixed(1)} ${unit} · ${panel.area_cm2.toLocaleString()} cm² template area\n${mode}\nWidth: ${source(panel.width_source)} · Length: ${source(panel.height_source)}\n${panel.pattern_side==='back'?'Back design not observed · ':''}Illustrative, not cutting stock`;
  }
  function show(panel){
    selected=panel.id;const text=description(panel);tooltip.hidden=true;if(info.textContent!==text)info.textContent=text;
    svg.querySelectorAll('[data-pattern]').forEach(n=>n.classList.toggle('selected',n.dataset.pattern===panel.id));
    for(const chip of el('pattern-piece-list').children){
      chip.setAttribute('aria-pressed',String(chip.dataset.pattern===selected));
    }
  }
  function draw(){
    if(!value)return;svg.replaceChildren();
    svg.setAttribute('viewBox',`0 0 ${value.view_box_cm.width} ${value.view_box_cm.height}`);
    svg.append(node('desc',{},value.notice));
    const box=value.view_box_cm;svg.append(node('rect',{x:0,y:0,width:box.width,height:box.height,fill:'#fff'}));
    for(const p of value.panels){
      const r=p.layout_cm,cx=r.x+r.width/2;
      const group=node('g',{'data-pattern':p.id});
      const points=p.outline.map(([u,v])=>`${r.x+u*r.width},${r.y+v*r.height}`).join(' ');
      const hit=node('polygon',{points,fill:'#fff',stroke:'#26382c','stroke-width':'1.4','vector-effect':'non-scaling-stroke',tabindex:0,role:'button','aria-label':description(p),'aria-describedby':'pattern-selection'});
      // Keep details in the fixed inspector; no native or cursor-following tooltip.
      hit.addEventListener('pointerenter',()=>show(p));
      hit.addEventListener('pointerleave',()=>tooltip.hidden=true);hit.addEventListener('focus',e=>show(p,e));hit.addEventListener('blur',()=>tooltip.hidden=true);
      hit.addEventListener('click',e=>show(p,e));
      hit.addEventListener('keydown',e=>{
        if(e.key==='Escape'){tooltip.hidden=true;hit.blur();}
        if(e.key==='Enter'||e.key===' '){e.preventDefault();show(p,e);}
        if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();const all=[...svg.querySelectorAll('polygon[tabindex]')],i=all.indexOf(hit);all[(i+(e.key==='ArrowRight'?1:all.length-1))%all.length].focus();}
      });
      group.append(hit);
      // A conventional alignment guide; neither measured fabric grain nor seam allowance.
      group.append(node('line',{x1:cx,y1:r.y+r.height*.35,x2:cx,y2:r.y+r.height*.78,stroke:'#26382c','stroke-width':'.18','stroke-dasharray':'1 1','pointer-events':'none'}));
      group.append(node('path',{d:`M ${cx-1} ${r.y+r.height*.40} L ${cx} ${r.y+r.height*.35} L ${cx+1} ${r.y+r.height*.40}`,fill:'none',stroke:'#26382c','stroke-width':'.18','pointer-events':'none'}));
      group.append(node('text',{x:cx,y:p.label_y_cm??9,'text-anchor':'middle','font-size':2.6,'font-weight':700,fill:'#17261f'},p.id+' · '+p.name));
      const inches=el('unit-in-btn').classList.contains('active'),unit=inches?'in':'cm',factor=inches?2.54:1;
      group.append(node('text',{x:cx,y:p.annotation_y_cm??box.height-14,'text-anchor':'middle','font-size':2.3,fill:'#17261f'},`${(r.width/factor).toFixed(1)} × ${(r.height/factor).toFixed(1)} ${unit}`));
      group.append(node('text',{x:cx,y:p.annotation_y_cm!==undefined?p.annotation_y_cm+4:box.height-9,'text-anchor':'middle','font-size':2.1,fill:'#435449'},p.area_cm2.toLocaleString()+' cm² template'));
      svg.append(group);
    }
    renderList();
  }
  function renderList(){
    const list=el('pattern-piece-list');list.replaceChildren();
    value.panels.forEach(p=>{const button=document.createElement('button');button.type='button';button.className='pattern-piece-chip';
      button.setAttribute('data-pattern',p.id);button.setAttribute('aria-pressed',String(selected===p.id));
      button.textContent=p.id+' · '+p.name;button.addEventListener('click',()=>{const target=svg.querySelector(`[data-pattern="${p.id}"] polygon`);target.focus();info.textContent=description(p);});list.append(button);});
    if(selected){const p=value.panels.find(p=>p.id===selected);if(p)show(p);}
  }
  async function open(id){
    const ticket=++version;value=null;selected=null;tooltip.hidden=true;svg.replaceChildren();info.textContent='Loading illustrative patterns…';el('pattern-piece-list').replaceChildren();
    setZoom(1);
    el('pattern-retry').hidden=true;
    el('pattern-warning').textContent='Illustrative patterns. Available fabric is verified separately.';
    try{
      const data=await window.EcoSegmentation.request(`/garments/${id}/panels/patterns`);
      if(ticket!==version)return;
      value=data;
      draw();el('pattern-warning').textContent='Illustrative patterns. Front and back templates add no available fabric.';
      info.textContent='';
    }catch(error){if(ticket===version){
      info.textContent=error.message+(window.ECOSTITCH_LEGACY_CUTTING_VIEW===true?' Cutting View remains available.':' Available fabric review remains available.');
      el('pattern-retry').hidden=false;
    }}
  }
  el('pattern-retry').addEventListener('click',()=>{const id=el('pattern-view-panel').dataset.garmentId;if(id)open(id);});
  function setZoom(next){
    zoom=Math.max(1,Math.min(3,next));svg.style.width=zoom*100+'%';svg.setAttribute('data-fit',String(zoom===1));
    el('pattern-fit').textContent=zoom===1?'Fit entire sheet':Math.round(zoom*100)+'% · Fit sheet';
    el('pattern-zoom-out').disabled=zoom===1;el('pattern-zoom-in').disabled=zoom===3;
    if(zoom===1)el('pattern-stage').scrollTo?.({left:0,top:0});tooltip.hidden=true;
  }
  el('pattern-zoom-out').addEventListener('click',()=>setZoom(zoom-.25));
  el('pattern-zoom-in').addEventListener('click',()=>setZoom(zoom+.25));
  el('pattern-fit').addEventListener('click',()=>setZoom(1));
  ['unit-cm-btn','unit-in-btn'].forEach(id=>el(id).addEventListener('click',draw));
  window.EcoPatternView={open};
})();
