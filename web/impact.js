/* Completed-upcycle impact and local, template-based product recommendations. */
document.addEventListener('eco:authenticated', () => {
  const api = window.ECOSTITCH_API_BASE;
  const byId = id => document.getElementById(id);
  const number = value => Number(value).toLocaleString(undefined,{maximumFractionDigits:2});
  const reserve=1;
  let summary = null, activeId = null, ideas = null, selected = null, requestVersion = 0;
  const screen = byId('recommendations-screen');
  const completeDialog = byId('completion-dialog');
  window.EcoPanelMap={draw:drawLayout};

  async function request(path, method='GET', body) {
    const response = await fetch(api+path,{method,headers:body===undefined?{}:{'Content-Type':'application/json'},
      body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(20000)});
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail==='string'?data.detail:'Could not update this project. Please retry.');
    return data;
  }

  let greenRequest = 0;

  async function refreshGreen() {
    const requestId = ++greenRequest;
    const message = byId('green-message');
    try {
      const data = await request('/local/green-meter');
      if (requestId !== greenRequest) return summary;
      summary = data;
      const weight = number(data.total_kg) + ' kg';
      byId('dashboard-completed').textContent = number(data.completed_upcycles);
      byId('dashboard-waste').textContent = weight;
      byId('green-completed').textContent = number(data.completed_upcycles);
      byId('green-waste').textContent = weight;
      byId('green-estimated').textContent = number(data.estimated_events);
      const rows = data.events.map(event => {
        const row = document.createElement('li');
        const info = document.createElement('div');
        const name = document.createElement('strong');
        name.textContent = event.product_name;
        const date = document.createElement('small');
        date.textContent = new Date(event.created_at).toLocaleDateString();
        info.append(name, date);
        const contribution = document.createElement('div');
        const amount = document.createElement('strong');
        amount.textContent = number(event.weight_kg) + ' kg';
        const basis = document.createElement('small');
        basis.textContent = event.weight_basis === 'seeded_estimate' ? 'Estimated' : 'Reported';
        contribution.append(amount, basis);
        row.append(info, contribution);
        return row;
      });
      byId('green-history').replaceChildren(...rows);
      message.textContent = rows.length ? '' : 'No completed upcycles yet.';
      return summary;
    } catch (error) {
      if (requestId !== greenRequest) return summary;
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.textContent = 'Retry';
      retry.addEventListener('click', () => refreshGreen().catch(() => {}));
      message.replaceChildren('Could not load Green Meter. ', retry);
      throw error;
    }
  }

  document.addEventListener('eco:green-open', () => refreshGreen().catch(() => {}));
  document.querySelectorAll('[data-close-dialog]').forEach(button=>button.addEventListener('click',()=>byId(button.dataset.closeDialog).close()));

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

  function openScreen(target){
    document.querySelectorAll('.screen').forEach(node=>node.classList.remove('active-screen'));
    target.classList.add('active-screen');
    target.querySelector('.screen-content').scrollTop=0;
  }

  async function showSelected(product,finish=false){
    if(!product||product.preview_only)return;
    selected=product;
    const id=activeId;
    byId('selected-idea').hidden=false;
    byId('selected-idea-title').textContent=product.name;
    byId('finish-product').textContent=product.name+' · '+product.size_label;
    byId('btn-complete-upcycle').disabled=ideas.completed;
    byId('idea-completion-status').textContent=ideas.completed?'Recorded in Green Meter.':'';
    byId('finish-export-status').textContent='';
    byId('stitching-export-status').textContent='';
    byId('stitching-section').hidden=true;
    openScreen(byId('product-preview-screen'));
    drawLayout(product);
    renderProductPanels(product);
    await window.EcoCutting.open(id,product,!ideas.completed);
    if(finish&&id===activeId){
      if(window.EcoCutting.isConfirmed(id)){
        document.dispatchEvent(new CustomEvent('eco:finish-project',{detail:{garmentId:id}}));
      }else if(ideas.completed){
        showHistoricalFinish(product);
      }
    }
  }

  const referencePhotos={
    everyday_tote:'tote',mini_tote:'tote',pocket_tote:'tote',zip_pouch:'pouch',small_pouch:'pouch',
    cushion_cover:'cushion',coaster:'coaster',bookmark:'bookmark',scarf:'scarf',
    placemat:'placemat',table_runner:'table-runner',patchwork_patch:'patchwork',cardholder:'cardholder'
  };
  function referencePhoto(product){
    const photo=referencePhotos[product.id];
    if(!photo)return null;
    const image=document.createElement('img');
    image.className='idea-reference';image.src=`assets/upcycling/${photo}.jpg`;
    image.alt=`${product.name} reference photograph`;image.loading='lazy';
    return image;
  }

  function showHistoricalFinish(product){
    byId('finish-product').textContent=product?.name||'Completed project';
    byId('finish-mockup').closest('section').hidden=true;
    byId('finish-cutting-pdf').hidden=true;
    byId('stitching-section').hidden=true;
    byId('btn-complete-upcycle').disabled=true;
    byId('idea-completion-status').textContent='Recorded in Green Meter.';
    openScreen(byId('project-finish-screen'));
    loadProjectName(activeId);
  }

  const projectName = byId('finish-project-name');
  const projectHeading = byId('finish-product-heading');
  const projectTitle = byId('finish-product');
  const nameForm = byId('project-name-form');
  const projectNameStatus = byId('project-name-status');
  const saveProjectName = byId('save-project-name');
  const editProjectName = byId('edit-project-name');
  const cancelProjectName = byId('cancel-project-name');
  let nameVersion = 0;
  function closeNameEditor(){
    nameForm.hidden=true;
    projectHeading.hidden=false;
  }
  editProjectName.addEventListener('click',()=>{
    projectName.value=projectName.defaultValue||projectTitle.textContent;
    projectNameStatus.textContent='';
    projectHeading.hidden=true;
    nameForm.hidden=false;
    projectName.focus();
    projectName.select();
  });
  cancelProjectName.addEventListener('click',()=>{
    projectNameStatus.textContent='';
    closeNameEditor();
    editProjectName.focus();
  });
  async function loadProjectName(id){
    const ticket=++nameVersion;
    closeNameEditor();
    projectName.defaultValue=projectName.value='';projectNameStatus.textContent='';
    editProjectName.disabled=saveProjectName.disabled=projectName.disabled=true;
    try{
      const project=await request(`/local/garments/${id}`);
      if(ticket===nameVersion&&id===activeId&&project.project_name){
        projectName.defaultValue=projectName.value=project.project_name;
        projectTitle.textContent=project.project_name;
      }
    }catch(error){if(ticket===nameVersion&&id===activeId)projectNameStatus.textContent=error.message;}
    finally{if(ticket===nameVersion&&id===activeId)editProjectName.disabled=saveProjectName.disabled=projectName.disabled=false;}
  }
  nameForm.addEventListener('submit',async event=>{
    event.preventDefault();
    const id=activeId,ticket=nameVersion,name=projectName.value.trim();
    if(!name){projectNameStatus.textContent='Enter a project name.';return;}
    saveProjectName.disabled=projectName.disabled=cancelProjectName.disabled=true;
    projectNameStatus.textContent='';
    try{
      const result=await request(`/local/garments/${id}/name`,'PUT',{name});
      if(ticket===nameVersion&&id===activeId){
        projectName.defaultValue=projectName.value=result.project_name;
        projectTitle.textContent=result.project_name;
        closeNameEditor();
        editProjectName.focus();
      }
    }catch(error){if(ticket===nameVersion&&id===activeId)projectNameStatus.textContent=error.message;}
    finally{if(ticket===nameVersion&&id===activeId)saveProjectName.disabled=projectName.disabled=cancelProjectName.disabled=false;}
  });

  document.addEventListener('eco:finish-project',event=>{
    const id=event.detail.garmentId;
    if(id!==activeId||!selected||!window.EcoCutting.isConfirmed(id)||!byId('product-preview-screen').classList.contains('active-screen'))return;
    byId('finish-mockup').closest('section').hidden=false;
    byId('finish-cutting-pdf').hidden=false;
    byId('finish-mockup').src=byId('cutting-mockup').src;
    openScreen(byId('project-finish-screen'));
    loadProjectName(id);

  });

  async function loadIdeas(destination=null){
    const version=++requestVersion,id=activeId;
    byId('ideas-maxi-update').hidden=true;
    byId('ideas-error').textContent='';byId('ideas-products').textContent='Checking area and template layouts…';byId('selected-idea').hidden=true;
    try{
      const data=await request(`/local/garments/${id}/recommendations?loss_percent=${reserve}`);
      if(version!==requestVersion)return;
      ideas=data;
      if(data.source_type==='maxi_dress'&&!data.completed){
        request(`/garments/${id}/measurements`).then(value=>{
          const calibration=value.confirmed?.measurements.calibration;
          if(version===requestVersion&&id===activeId&&calibration?.template_garment_type==='maxi_dress'&&calibration.template_scope!=='full_dress'){
            byId('ideas-maxi-update').hidden=false;
          }
        }).catch(()=>{});
      }
      const list=byId('ideas-products');list.replaceChildren();
      const current=data.selected_product&&data.selected_product.source_fingerprint===data.source_fingerprint?data.selected_product:null;
      const candidates=data.candidates.filter(product=>!product.preview_only);
      for(const product of candidates){
        const card=document.createElement('article');card.className='idea-card';
        const photo=referencePhoto(product);
        if(photo)card.append(photo);
        const title=document.createElement('h2');title.textContent=product.name;
        const size=document.createElement('p');
        size.textContent=product.size_label+(Number.isFinite(product.utilization_percent)?` · ${product.utilization_percent}% estimated use`:'');
        const choose=document.createElement('button');choose.type='button';choose.className='idea-choose';
        choose.textContent=current?.id===product.id?'Open preview':'Select';choose.disabled=data.completed&&current?.id!==product.id;
        choose.addEventListener('click',async()=>{
          choose.disabled=true;
          try{
            if(current?.id!==product.id){
              const choice=await request(`/local/garments/${id}/selection`,'POST',{product_id:product.id,loss_percent:reserve});
              if(activeId!==id||version!==requestVersion)return;
              ideas.selected_product=choice;
            }
            if(screen.classList.contains('active-screen'))await showSelected(current?.id===product.id?current:product,Boolean(data.completed));
          }catch(error){byId('ideas-error').textContent=error.message;}
          finally{choose.disabled=data.completed&&current?.id!==product.id;}
        });
        card.append(title,size);
        card.append(choose);list.append(card);
      }
      if(!candidates.length&&!data.back_options?.length)list.textContent='No product fits the current fabric. Check the fit details below.';
      for(const product of data.back_options||[]){
          const row=document.createElement('article');row.className='idea-card';
          const photo=referencePhoto(product);
          if(photo)row.append(photo);
          const title=document.createElement('h2');title.textContent=product.name;
          const details=document.createElement('p');
          details.textContent=`${product.size_label} · Includes estimated back fabric`;
          row.append(title,details);list.append(row);
          row.title=product.material_note;
      }
      const excluded=byId('ideas-excluded');excluded.replaceChildren();
      const backIds=new Set(data.back_options?.map(product=>product.id));
      const rejected=data.excluded.filter(item=>referencePhotos[item.id]&&!backIds.has(item.id));
      if(rejected.length){
        const details=document.createElement('details'),title=document.createElement('summary');title.textContent=`Why ${rejected.length} other products weren't suggested`;details.append(title);
        const reasons={insufficient_area:'Needs more usable fabric.',no_layout_found:'The pieces did not fit the available panels.',garment_compatibility:'Unsuitable garment category.',fabric_suitability:'Needs a different fabric.'};
        rejected.forEach(item=>{const row=document.createElement('p');row.textContent=`${item.name}: ${reasons[item.reason]||item.reason}`;details.append(row);});excluded.append(details);
      }
      const saved=current&&!current.preview_only?current:null;
      if(destination&&screen.classList.contains('active-screen')){
        if(saved)await showSelected(saved,destination==='finish');
        else if(destination==='finish'&&data.completed)showHistoricalFinish(data.selected_product);
      }
    }catch(error){if(version===requestVersion){byId('ideas-products').replaceChildren();byId('ideas-error').textContent=error.message;}}
  }

  function openRecommendations({garmentId,destination,historical}){
    activeId=garmentId;selected=null;ideas=null;
    window.EcoCutting?.close();
    if(destination==='finish'&&historical){
      showHistoricalFinish(historical.selected_product);
      return;
    }
    openScreen(screen);
    return loadIdeas(destination);
  }
  window.EcoRecommendations={open:openRecommendations};
  document.addEventListener('eco:show-recommendations',event=>openRecommendations(event.detail));
  byId('ideas-review-measurements').addEventListener('click',async()=>{
    const id=activeId;
    try{
      const project=await request(`/local/garments/${id}`);
      if(id===activeId&&screen.classList.contains('active-screen'))window.EcoWorkflowProject.open(2,project);
    }catch(error){byId('ideas-error').textContent=error.message;}
  });
  byId('btn-complete-upcycle').addEventListener('click',async()=>{
    if(!selected||selected.preview_only||ideas.completed||!window.EcoCutting.isConfirmed(activeId))return;
    byId('completion-weight').value='';byId('completion-error').textContent='';
    if(!summary)try{await refreshGreen();}catch(_){}
    const button=byId('btn-complete-upcycle');button.disabled=true;
    try{
      const garment=await request(`/local/garments/${activeId}`);
      byId('completion-weight-help').textContent=`Leave blank to use the project estimate (${summary?.weights_kg[garment.garment_type]??'default'} kg), or enter your garment’s weight.`;
      if(!completeDialog.open)completeDialog.showModal();
    }catch(error){byId('idea-completion-status').textContent=error.message;}
    finally{button.disabled=Boolean(ideas?.completed);}

  });
  byId('btn-confirm-completion').addEventListener('click',async()=>{
    const input=byId('completion-weight'),weight=input.value===''?null:Number(input.value),id=activeId;
    if(!input.validity.valid||(weight!==null&&(!Number.isFinite(weight)||weight<=0||weight>20))){byId('completion-error').textContent='Enter a weight above 0 and at most 20 kg, or leave it blank.';return;}
    const button=byId('btn-confirm-completion');button.disabled=true;
    try{const event=await request(`/local/garments/${id}/completion`,'PUT',{weight_kg:weight});completeDialog.close();
      if(activeId===id){
        byId('completion-saved-weight').textContent=`You saved ${number(event.weight_kg)} kg of ${event.weight_basis==='seeded_estimate'?'estimated ':''}clothing waste.`;
        byId('completion-success').showModal();
      }document.dispatchEvent(new Event('eco:impact-changed'));if(activeId===id){ideas.completed=true;byId('btn-complete-upcycle').disabled=true;byId('idea-completion-status').textContent='Recorded in Green Meter.';}}
    catch(error){byId('completion-error').textContent=error.message;}
    finally{button.disabled=false;}
  });
  document.addEventListener('eco:impact-changed',()=>refreshGreen().catch(()=>{}));
  refreshGreen().catch(()=>{});
});
