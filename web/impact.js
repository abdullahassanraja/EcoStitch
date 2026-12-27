/* Completed-upcycle impact and local, template-based product recommendations. */
document.addEventListener('eco:authenticated', () => {
  const api = window.ECOSTITCH_API_BASE;
  const byId = id => document.getElementById(id);
  const number = value => Number(value).toLocaleString(undefined,{maximumFractionDigits:2});
  let summary = null, activeId = null, ideas = null, selected = null, requestVersion = 0;
  const screen = byId('recommendations-screen');
  const greenDialog = byId('green-dialog');
  const completeDialog = byId('completion-dialog');

  async function request(path, method='GET', body) {
    const response = await fetch(api+path,{method,headers:body===undefined?{}:{'Content-Type':'application/json'},
      body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(20000)});
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail==='string'?data.detail:'Could not update this project. Please retry.');
    return data;
  }

  async function refreshGreen() {
    const card=byId('hero-impact-card');
    try {
      summary=await request('/local/green-meter');
      const empty=summary.total_kg.toFixed(2)==='0.00';
      card.classList.toggle('green-meter-empty',empty);
      card.querySelector('.hero-stat-number').textContent=empty?'Start greener.':`${summary.total_kg.toFixed(2)} kg`;
      card.querySelector('.impact-pill-badge span').textContent=empty?'Your first chapter':summary.estimated_events?'Estimated impact':'Completed upcycles';
      card.querySelector('.hero-stat-subtitle').textContent=!empty&&summary.completed_upcycles
        ? `${summary.completed_upcycles} completed upcycle${summary.completed_upcycles===1?'':'s'}. Clothing waste diverted, based on ${summary.estimated_events?'estimated and reported':'reported'} garment weights.`
        : 'Help make the world greener. Give one garment a second life and watch your contribution grow.';
      return summary;
    } catch (error) {
      card.classList.remove('green-meter-empty');
      card.querySelector('.hero-stat-number').textContent='— kg';
      card.querySelector('.hero-stat-subtitle').textContent='Green Meter unavailable. Open this card to retry.';
      throw error;
    }
  }

  async function openGreen() {
    const content=byId('green-dialog-content');content.textContent='Loading your contributions…';
    if(!greenDialog.open)greenDialog.showModal();
    try {
      const data=await refreshGreen();content.replaceChildren();
      const total=document.createElement('div');total.className='green-total';
      const mass=document.createElement('strong');mass.textContent=`${data.total_kg.toFixed(2)} kg`;
      const count=document.createElement('span');count.textContent=`Clothing waste diverted • ${data.completed_upcycles} completed upcycles`;
      total.append(mass,count);content.append(total);
      const method=document.createElement('p');method.textContent='Only completed upcycles count. Default garment weights are project estimates; enter your own weighed value when completing a project.';content.append(method);
      if(!data.events.length){const empty=document.createElement('p');empty.textContent='Your greener chapter starts with one garment. Complete your first upcycle to see your contribution here.';content.append(empty);}
      for(const event of data.events){
        const row=document.createElement('div');row.className='green-event';
        const info=document.createElement('div');const title=document.createElement('strong');title.textContent=event.product_name;
        const detail=document.createElement('small');detail.textContent=`${number(event.weight_kg)} kg • ${event.weight_basis==='seeded_estimate'?'Default estimate':'Reported weight'} • ${new Date(event.created_at).toLocaleDateString()}`;
        info.append(title,document.createElement('br'),detail);
        const undo=document.createElement('button');undo.type='button';undo.textContent='Undo';
        undo.addEventListener('click',async()=>{undo.disabled=true;try{await request(`/local/garments/${event.garment_id}/completion`,'DELETE');document.dispatchEvent(new Event('eco:impact-changed'));await openGreen();if(activeId===event.garment_id)await loadIdeas();}catch(error){undo.disabled=false;detail.textContent=error.message;}});
        row.append(info,undo);content.append(row);
      }
    } catch(error){content.textContent=error.message;}
  }
  byId('hero-impact-card').addEventListener('click',openGreen);
  byId('hero-impact-card').addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();openGreen();}});
  document.querySelectorAll('[data-close-dialog]').forEach(button=>button.addEventListener('click',()=>byId(button.dataset.closeDialog).close()));

  function productIcon(product){
    const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 64 64');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','2');
    const path=document.createElementNS(ns,'path');
    const clothing={shorts:'M14 12h36l5 40H35l-3-20-3 20H9z M14 20h36 M32 20v12',
      child_shirt:'M22 12L8 21l8 12 6-4v25h22V29l6 4 8-12-14-9c-3 9-19 9-22 0z',
      vest:'M23 10l9 12 9-12 12 15-9 7v22H20V32l-9-7z M32 22v32'};
    if(clothing[product.family]){path.setAttribute('d',clothing[product.family]);svg.append(path);return svg;}
    path.setAttribute('d',product.id==='cushion_cover'?'M10 10h44v44H10z M16 16h32v32H16z M16 39l32-17':product.id==='scrunchie'?'M32 10C48 3 62 22 52 34C62 48 42 62 31 52C16 61 2 42 12 31C3 16 22 3 32 10Z M24 25c-8 10 8 22 15 10c5-10-9-17-15-10Z':product.category==='Bag'?'M12 22h40l4 34H8z M22 24V15c0-13 20-13 20 0v9 M14 48h36':'M9 19h46v31H9z M9 24h46 M15 19v-5h8v5 M17 30h29');svg.append(path);return svg;
  }

  function tracePattern(ctx,outline,x,y,w,h){
    ctx.beginPath();outline.forEach(([u,v],i)=>i?ctx.lineTo(x+u*w,y+v*h):ctx.moveTo(x+u*w,y+v*h));ctx.closePath();
  }

  function drawLayout(product){
    const canvas=byId('idea-layout'),stocks=product.layout;
    const list=byId('source-placement-list');list.replaceChildren();
    canvas.height=Math.max(1,Math.ceil(stocks.length/2))*220;
    const scale=stocks.length?Math.min(270/Math.max(...stocks.map(s=>s.width_cm)),155/Math.max(...stocks.map(s=>s.height_cm))):1;
    const context=canvas.getContext('2d');context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);
    stocks.forEach((stock,index)=>{
      const left=(index%2)*320+22,top=Math.floor(index/2)*220+40;
      const x=left+(270-stock.width_cm*scale)/2;
      context.fillStyle='#263b30';context.font='bold 13px sans-serif';context.textAlign='left';context.fillText(`${stock.id} · ${stock.name||stock.source_id}`,left,top-14,270);
      tracePattern(context,stock.outline,x,top,stock.width_cm*scale,stock.height_cm*scale);
      context.fillStyle='#d9e2e8';context.fill();context.strokeStyle='#6c8495';context.lineWidth=1;context.stroke();
      (stock.holes||[]).forEach(hole=>{tracePattern(context,hole,x,top,stock.width_cm*scale,stock.height_cm*scale);context.fillStyle='#fff';context.fill();context.strokeStyle='#a84c59';context.stroke();});
      stock.placements.forEach(p=>{const px=x+p.x_cm*scale,py=top+p.y_cm*scale,w=p.width_cm*scale,h=p.height_cm*scale;
        tracePattern(context,p.cut_outline||[[0,0],[1,0],[1,1],[0,1]],px,py,w,h);context.fillStyle='#ccff00';context.fill();context.strokeStyle='#4e6a16';context.stroke();
        if(w>26&&h>12){context.font='10px sans-serif';context.fillStyle='#20320d';context.fillText('P'+p.piece_id,px+3,py+12,w-5);}});
      const row=document.createElement('p');row.textContent=`${stock.id} · ${stock.name||stock.source_id}: `+stock.placements.map(p=>`P${p.piece_id} ${p.name} (${p.width_cm} × ${p.height_cm} cm${p.rotated?', rotated':''}${p.mirrored?', mirrored':''})`).join('; ');list.append(row);
    });
  }

  function renderProductPanels(product){
    const grid=byId('product-panel-grid');grid.replaceChildren();
    const scale=Math.min(240/Math.max(...product.pieces.map(p=>p.width_cm)),140/Math.max(...product.pieces.map(p=>p.height_cm)));
    product.pieces.forEach((piece,index)=>{
      const card=document.createElement('article');card.className='product-panel-card';
      const title=document.createElement('strong');title.textContent=`P${index+1} · ${piece.name} × ${piece.quantity}`;
      const preview=document.createElement('canvas');preview.width=320;preview.height=220;
      preview.setAttribute('role','img');preview.setAttribute('aria-label',`${piece.name}, cut ${piece.quantity}, ${piece.width_cm} by ${piece.height_cm} cm, includes ${piece.seam_allowance_cm} cm seam allowance`);
      const ctx=preview.getContext('2d');
      const w=piece.width_cm*scale,h=piece.height_cm*scale,x=(320-w)/2,y=(220-h)/2,sa=piece.seam_allowance_cm*scale;
      ctx.fillStyle='#fff';ctx.fillRect(0,0,320,220);
      ctx.strokeStyle='#244a31';ctx.lineWidth=2;
      if(piece.cut_outline){tracePattern(ctx,piece.cut_outline,x,y,w,h);ctx.stroke();}else ctx.strokeRect(x,y,w,h);
      ctx.setLineDash([5,4]);ctx.lineWidth=1;
      if(piece.seam_line){tracePattern(ctx,piece.seam_line,x,y,w,h);ctx.stroke();}else ctx.strokeRect(x+sa,y+sa,w-2*sa,h-2*sa);
      ctx.setLineDash([]);
      ctx.fillStyle='#173d2b';ctx.font='bold 13px sans-serif';ctx.textAlign='center';ctx.fillText(`${piece.width_cm} cm`,160,y-12);
      ctx.save();ctx.translate(x-12,110);ctx.rotate(-Math.PI/2);ctx.fillText(`${piece.height_cm} cm`,0,0);ctx.restore();
      const dims=document.createElement('small');dims.textContent=`${piece.cut_outline?'Seam-line bounds':'Finished'} ${piece.finished_width_cm} × ${piece.finished_height_cm} cm · Cut ${piece.width_cm} × ${piece.height_cm} cm${piece.mirror_pair?' · Mirror pair':''}`;
      card.append(title,preview,dims);grid.append(card);
    });
  }

  function showSelected(product){
    selected=product;
    byId('selected-idea').hidden=!product;
    if(!product)return;
    byId('selected-idea-title').textContent=product.name;
    window.EcoCutting?.open(activeId,product);
    drawLayout(product);
    renderProductPanels(product);
    byId('selected-fit-explanation').textContent=product.fit_explanation || 'All cut pieces fit within the estimated source panels.';
    const pieces=byId('selected-idea-pieces');pieces.replaceChildren();
    product.pieces.forEach(piece=>{const row=document.createElement('div');row.className='idea-piece';const title=document.createElement('strong');title.textContent=`${piece.name} × ${piece.quantity}`;const dims=document.createElement('span');dims.textContent=`${piece.width_cm} × ${piece.height_cm} cm (cut)`;row.append(title,dims);pieces.append(row);});
    byId('selected-idea-extras').textContent='Difficulty: '+product.difficulty+'. Tools: needle or sewing machine, scissors and ruler. Supplies: '+(product.additional_supplies||product.extras).join(', ')+'. '+product.fabric_requirements.construction;
    byId('btn-complete-upcycle').disabled=ideas.completed;
    byId('idea-completion-status').textContent=ideas.completed?'Completed and recorded in your Green Meter. You can undo this from the meter.':'Mark complete only after you finish making the product.';
  }

  async function loadIdeas(initial=false){
    const version=++requestVersion,id=activeId;
    byId('ideas-error').textContent='';byId('ideas-products').textContent='Checking area and template layouts…';byId('selected-idea').hidden=true;
    byId('btn-refresh-ideas').disabled=true;
    try{
      const reserve=Number(byId('fabric-reserve').value);
      const data=await request(`/local/garments/${id}/recommendations?loss_percent=${reserve}`);
      if(version!==requestVersion)return;
      if(initial&&data.selected_product&&data.selected_product.loss_percent!==reserve){const saved=String(data.selected_product.loss_percent),select=byId('fabric-reserve');if(!Array.from(select.options).some(option=>option.value===saved))select.add(new Option(saved+'%',saved));select.value=saved;return await loadIdeas(false);}
      ideas=data;
      const area=byId('ideas-area');area.replaceChildren();const amount=document.createElement('strong');amount.textContent=`${number(data.available_area_cm2)} cm²`;const text=document.createElement('div');text.textContent=`Available after ${reserve}% reserve • ${number(data.source_area_cm2)} cm² estimated source area`;area.append(amount,text);
      const list=byId('ideas-products');list.replaceChildren();
      const current=data.selected_product&&data.selected_product.loss_percent===reserve&&data.selected_product.source_fingerprint===data.source_fingerprint?data.selected_product:null;
      for(const [rank,product] of data.candidates.entries()){
        const card=document.createElement('article');card.className='idea-card'+(current?.id===product.id?' selected':'');
        const top=document.createElement('div');top.className='idea-card-top';const icon=document.createElement('div');icon.className='idea-icon';icon.append(productIcon(product));
        const heading=document.createElement('div');const category=document.createElement('div');category.className='idea-category';category.textContent=(rank===0?`Best fabric use • ${product.category}`:product.category)+' · '+product.size_label;const title=document.createElement('h2');title.textContent=product.name;heading.append(category,title);top.append(icon,heading);
        const description=document.createElement('p');description.textContent=product.description+' · '+product.difficulty+' difficulty';
        const fit=document.createElement('span');fit.className='idea-fit';fit.textContent=product.prototype?'Prototype · geometry fit only':'Geometry fits · check fabric condition';
        const stats=document.createElement('div');stats.className='idea-stats';const required=document.createElement('span');required.textContent=`${number(product.required_area_cm2)} cm² needed`;const use=document.createElement('strong');use.textContent=`${product.utilization_percent}% use`;stats.append(required,use);
        const choose=document.createElement('button');choose.type='button';choose.className='idea-choose';choose.textContent=current?.id===product.id?'Selected ✓':'Choose '+product.name;choose.disabled=data.completed;
        choose.addEventListener('click',async()=>{choose.disabled=true;try{const choice=await request(`/local/garments/${id}/selection`,'POST',{product_id:product.id,loss_percent:reserve});if(activeId===id&&version===requestVersion){ideas.selected_product=choice;await loadIdeas();byId('selected-idea').scrollIntoView({behavior:'smooth',block:'start'});}}catch(error){byId('ideas-error').textContent=error.message;}finally{choose.disabled=Boolean(ideas?.completed);}});
        const explanation=document.createElement('p');explanation.textContent=product.fit_explanation;
        const material=document.createElement('p');material.textContent=product.material_note;
        card.append(top,description,fit,explanation,material,stats,choose);list.append(card);
      }
      if(!data.candidates.length)list.textContent='No supported product passes the current fabric, area and geometric-fit checks. See the reasons below. A smaller reserve cannot fix damage or a piece that is too narrow.';
      const excluded=byId('ideas-excluded');excluded.replaceChildren();
      if(data.excluded.length){
        const details=document.createElement('details'),title=document.createElement('summary');title.textContent=`Why ${data.excluded.length} other products weren't suggested`;details.append(title);
        const reasons={insufficient_area:'Not enough confirmed usable fabric after reserve.',no_layout_found:'The conservative search could not fit every required piece without crossing boundaries or damage; this is not proof that no layout exists.',garment_compatibility:'Not recommended for this garment category.',fabric_suitability:'The confirmed fabric appearance is not supported by this product template.'};
        data.excluded.forEach(item=>{const row=document.createElement('p');row.textContent=`${item.name}: ${reasons[item.reason]||item.reason}`;details.append(row);});excluded.append(details);
      }
      const freshCurrent=current ? data.candidates.find(p=>p.id===current.id) : null;
      showSelected(freshCurrent);
    }catch(error){if(version===requestVersion){byId('ideas-products').replaceChildren();byId('ideas-error').textContent=error.message;byId('ideas-area').textContent='Could not load recommendations. Press Update to retry.';}}
    finally{if(version===requestVersion)byId('btn-refresh-ideas').disabled=false;}
  }

  document.addEventListener('eco:show-recommendations',event=>{
    activeId=event.detail.garmentId;selected=null;ideas=null;byId('fabric-reserve').value=String(window.EcoAuth?.user?.preferences?.fabric_reserve??10);
    document.querySelectorAll('.screen').forEach(node=>node.classList.remove('active-screen'));screen.classList.add('active-screen');screen.querySelector('.screen-content').scrollTop=0;loadIdeas(true);
  });
  byId('btn-product-pdf').addEventListener('click',async()=>{
    if(!selected)return;
    const button=byId('btn-product-pdf'),id=activeId,productId=selected.id,paper=byId('product-paper').value;
    button.disabled=true;byId('ideas-error').textContent='';
    try{
      const response=await fetch(`${api}/local/garments/${id}/product-pattern.pdf?paper=${paper}`,{signal:AbortSignal.timeout(30000)});
      if(!response.ok){const error=await response.json();throw new Error(error.detail||'Could not export the product panels.');}
      const blob=await response.blob(),url=URL.createObjectURL(blob),link=document.createElement('a');
      link.href=url;link.download=`ecostitch-${productId}-${paper}.pdf`;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
    }catch(error){byId('ideas-error').textContent=error.message;}
    finally{button.disabled=false;}
  });
  byId('btn-ideas-back').addEventListener('click',()=>{++requestVersion;screen.classList.remove('active-screen');byId('panels-screen').classList.add('active-screen');});
  byId('btn-refresh-ideas').addEventListener('click',()=>loadIdeas());
  byId('btn-complete-upcycle').addEventListener('click',async()=>{
    if(!selected||ideas.completed)return;
    byId('completion-weight').value='';byId('completion-error').textContent='';
    if(!summary)try{await refreshGreen();}catch(_){}
    const button=byId('btn-complete-upcycle');button.disabled=true;
    try{
      const garment=await request(`/local/garments/${activeId}`);
      byId('completion-weight-help').textContent=`Leave blank to use the project estimate (${summary?.weights_kg[garment.garment_type]??'default'} kg), or enter your garment’s weight.`;
      if(!completeDialog.open)completeDialog.showModal();
    }catch(error){byId('ideas-error').textContent=error.message;}
    finally{button.disabled=Boolean(ideas?.completed);}

  });
  byId('btn-confirm-completion').addEventListener('click',async()=>{
    const input=byId('completion-weight'),weight=input.value===''?null:Number(input.value),id=activeId;
    if(!input.validity.valid||(weight!==null&&(!Number.isFinite(weight)||weight<=0||weight>20))){byId('completion-error').textContent='Enter a weight above 0 and at most 20 kg, or leave it blank.';return;}
    const button=byId('btn-confirm-completion');button.disabled=true;
    try{await request(`/local/garments/${id}/completion`,'PUT',{weight_kg:weight});completeDialog.close();await refreshGreen();document.dispatchEvent(new Event('eco:impact-changed'));if(activeId===id)await loadIdeas();}
    catch(error){byId('completion-error').textContent=error.message;}
    finally{button.disabled=false;}
  });
  document.addEventListener('eco:impact-changed',()=>refreshGreen().catch(()=>{}));
  refreshGreen().catch(()=>{});
});
