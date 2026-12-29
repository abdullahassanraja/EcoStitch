/* Photograph-backed panels and mask-constrained part reassignment. */
(() => {
  const el = id => document.getElementById(id);
  const screen = el('panels-screen'), view = el('hybrid-preview'), ctx = view.getContext('2d');
  const select = el('panel-part'), label = el('panel-label'), message = el('panel-review-message');
  const request = (path, body) => window.EcoSegmentation.request(path, body);
  let state, record, photo, usable, excluded, masks = {}, textures = {}, busy = false, dirty = false;
  let editing = false, drawing = false, previous = null, version = 0;
  let representation='pattern',project=null;
  const legacy = window.ECOSTITCH_LEGACY_CUTTING_VIEW === true;
  const dialog = el('panel-fabric-dialog');
  if (!legacy) {
    screen.querySelector('.panel-view-tabs').hidden = true;
    el('panel-fabric-body').append(el('cutting-view-panel'), el('cutting-controls'));
    el('panel-close-review').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      setView('pattern');
      if(dirty&&state&&!busy)open(state.garment_id);
    });
  }
  const sheetDialog=el('pattern-sheet-dialog'),sheetStage=el('pattern-stage');
  const sheetHome=sheetStage.parentElement;
  el('pattern-fit').addEventListener('click',()=>{
    el('pattern-sheet-body').append(sheetStage);
    sheetDialog.showModal();
  });
  sheetDialog.addEventListener('close',()=>sheetHome.insertBefore(sheetStage,el('pattern-warning')));
  function openFabric() {
    if (!state || busy) return;
    if (!dialog.open) dialog.showModal();
    setView('cutting');
    el('panel-dialog-status').textContent = '';
  }
  function setView(next){
    representation=next;
    el('pattern-view-panel').hidden=el('pattern-controls').hidden=legacy&&next!=='pattern';
    el('cutting-view-panel').hidden=el('cutting-controls').hidden=next!=='cutting';
    el('show-pattern-view').setAttribute('aria-pressed',String(next==='pattern'));
    el('show-cutting-view').setAttribute('aria-pressed',String(next==='cutting'));
    controls();if(next==='cutting')draw();
  }
  el('show-pattern-view').addEventListener('click',()=>setView('pattern'));
  el('show-cutting-view').addEventListener('click',()=>setView('cutting'));
  const canvas = (w, h) => { const c = document.createElement('canvas'); c.width=w; c.height=h; return c; };
  function fitPreview() {
    const available=view.parentElement.clientWidth;
    if(!available || !view.width || !view.height)return;
    // Use one scale for both CSS axes, including tall trouser legs and editing.
    const scale=Math.min(available/view.width,Math.min(400,window.innerHeight*.48)/view.height);
    view.style.width=(view.width*scale)+'px';
    view.style.height=(view.height*scale)+'px';
  }
  new ResizeObserver(fitPreview).observe(view.parentElement);
  window.addEventListener('resize',fitPreview);
  const load = async url => {
    const response = await fetch(new URL(url, window.ECOSTITCH_API_BASE).href, {cache:'no-store'});
    if (!response.ok) throw new Error('Could not load panel photograph or mask');
    const objectUrl = URL.createObjectURL(await response.blob());
    try { const image = new Image(); image.src = objectUrl; await image.decode(); return image; }
    finally { URL.revokeObjectURL(objectUrl); }
  };
  async function maskCanvas(url) {
    const image = await load(url), c = canvas(image.width, image.height), x = c.getContext('2d');
    x.drawImage(image, 0, 0); const data = x.getImageData(0, 0, c.width, c.height);
    for (let i=0; i<data.data.length; i+=4) { const alpha=data.data[i]>127?255:0; data.data[i]=data.data[i+1]=data.data[i+2]=255; data.data[i+3]=alpha; }
    x.putImageData(data, 0, 0); return c;
  }
  function controls() {
    el('cutting-controls').querySelectorAll('button,input,select').forEach(v => v.disabled=busy || !state);
    const confirmed = Boolean(state?.confirmed && !dirty && !busy);
    el('panel-save-status').textContent=screen.dataset.panelsLoading?'Preparing panels…':dirty?'Unsaved changes':'';
    el('btn-find-products').disabled = el('btn-export-pdf').disabled = !confirmed;
    el('panel-dialog-confirm').disabled = busy || !state;
    el('panel-confirm').textContent = !legacy ? 'Explore products' : busy ? 'Saving…' : confirmed ? 'View product recommendations →' : representation==='pattern' ? 'Review Cutting View →' : 'Confirm & see products →';
    el('panel-confirm').disabled = busy || !state;
    el('panel-edit').textContent = editing ? 'Show fabric panels' : 'Adjust boundaries';
    view.style.cursor = editing ? 'crosshair' : 'default';
    el('panel-brush-controls').hidden = !editing;
  }
  function changed() {
    dirty=true; message.textContent='Unsaved corrections. Confirm to recalculate dimensions, area and recommendations.'; controls();
  }
  function fabricBounds(usable, excluded) {
    const {width,height}=usable;
    const alpha=usable.getContext('2d').getImageData(0,0,width,height).data;
    const damage=excluded.getContext('2d').getImageData(0,0,width,height).data;
    let left=width,top=height,right=-1,bottom=-1;
    for(let y=0;y<height;y++)for(let x=0;x<width;x++){
      const offset=(y*width+x)*4+3;
      if(!alpha[offset]&&!damage[offset])continue;
      left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);
    }
    if(right<left)return {left:0,top:0,width,height};
    return {left,top,width:right-left+1,height:bottom-top+1};
  }

  let reviewBounds;
  function drawFabricReview() {
    const {left,top,width,height}=reviewBounds;
    const padding=12;
    view.width=width+2*padding;
    view.height=height+2*padding;
    fitPreview();
    const tint=canvas(width,height), layer=tint.getContext('2d');
    const crop=(context,image)=>context.drawImage(image,left,top,width,height,0,0,width,height);
    ctx.save();
    ctx.translate(padding,padding);
    for(const p of record.panels){
      layer.clearRect(0,0,width,height);
      crop(layer,masks[p.id]);
      layer.globalCompositeOperation='source-in';
      crop(layer,photo);
      layer.globalCompositeOperation='source-atop';
      layer.fillStyle=p.color || '#ceff00';
      layer.globalAlpha=p.id===select.value ? .48 : .12;
      layer.fillRect(0,0,width,height);
      layer.globalAlpha=1;
      layer.globalCompositeOperation='source-over';
      ctx.drawImage(tint,0,0);
    }
    layer.clearRect(0,0,width,height);
    crop(layer,excluded);
    layer.globalCompositeOperation='source-in';
    layer.fillStyle='#e72f58';
    layer.fillRect(0,0,width,height);
    ctx.drawImage(tint,0,0);
    ctx.restore();
  }

  function draw() {
    if (!record || !photo) return;
    if (!legacy && representation==='cutting') { drawFabricReview(); return; }
    const legend=el('hybrid-panel-legend');legend.replaceChildren();
    const showInches=el('unit-in-btn').classList.contains('active');
    for(const p of record.panels){const item=document.createElement('div'),name=document.createElement('strong'),dimensions=document.createElement('span');name.textContent=record.labels[p.id];dimensions.textContent=`${(p.dimensions_cm.width/(showInches?2.54:1)).toFixed(1)} × ${(p.dimensions_cm.height/(showInches?2.54:1)).toFixed(1)} ${showInches?'in':'cm'} · ${p.area_cm2.toLocaleString()} cm²`;item.append(name,dimensions);legend.append(item);}
    legend.hidden=editing;
    if (editing) {
      view.width=photo.width; view.height=photo.height; fitPreview();ctx.drawImage(photo,0,0);
      Object.keys(masks).forEach((id,index) => {
        const tint=canvas(photo.width,photo.height), x=tint.getContext('2d'); x.drawImage(masks[id],0,0);
        x.globalCompositeOperation='source-in'; x.fillStyle=['#63baac','#e5b867','#a2ba70','#bb98d2'][index%4]; x.fillRect(0,0,tint.width,tint.height);
        ctx.globalAlpha=id===select.value? .6:.25; ctx.drawImage(tint,0,0); ctx.globalAlpha=1;
      });
      const red=canvas(photo.width,photo.height), x=red.getContext('2d');x.drawImage(excluded,0,0);x.globalCompositeOperation='source-in';x.fillStyle='#e72f58';x.fillRect(0,0,red.width,red.height);ctx.globalAlpha=.7;ctx.drawImage(red,0,0);ctx.globalAlpha=1;
      el('panel-view-caption').textContent='Paint to reassign visible fabric to the selected part. Pink = excluded damage and clearance. Nothing outside usable fabric can be assigned.';
      return;
    }
    const panels=record.panels, pad=28, gap=24;
    if(!panels.length){view.width=1;view.height=1;fitPreview();return;}
    view.width=1200;
    const total=panels.reduce((sum,p)=>sum+p.dimensions_cm.width,0), maxH=Math.max(...panels.map(p=>p.dimensions_cm.height));
    const scale=Math.min((view.width-pad*2-gap*(panels.length-1))/total,720/maxH);
    view.height=Math.ceil(maxH*scale+pad*2);fitPreview();ctx.clearRect(0,0,view.width,view.height);
    let x=(view.width-total*scale-gap*(panels.length-1))/2;
    for(const p of panels) {
      const w=p.dimensions_cm.width*scale, h=p.dimensions_cm.height*scale, y=pad+(maxH*scale-h)/2;
      if(textures[p.id])ctx.drawImage(textures[p.id],x,y,w,h);
      ctx.strokeStyle=p.color;ctx.lineWidth=2;
      for(const loop of [...(p.outlines||[p.outline]),...(p.holes||[])]){ctx.beginPath();loop.forEach(([u,v],i)=>i?ctx.lineTo(x+u*w,y+v*h):ctx.moveTo(x+u*w,y+v*h));ctx.closePath();ctx.stroke();}
      x+=w+gap;
    }
    // Preserve the existing PDF export contract using this same honest preview.
    const old=el('panels-canvas');old.width=view.width;old.height=view.height+85;
    const exportCtx=old.getContext('2d');exportCtx.drawImage(view,0,0);exportCtx.fillStyle='#17261f';exportCtx.textAlign='center';
    x=(view.width-total*scale-gap*(panels.length-1))/2;
    for(const p of panels){
      const w=p.dimensions_cm.width*scale;
      exportCtx.font='600 20px sans-serif';exportCtx.fillText(record.labels[p.id],x+w/2,view.height+28,w);
      exportCtx.font='18px sans-serif';exportCtx.fillText(`${p.dimensions_cm.width.toFixed(1)} × ${p.dimensions_cm.height.toFixed(1)} cm · ${p.area_cm2.toLocaleString()} cm²`,x+w/2,view.height+57,w);
      x+=w+gap;
    }
    el('panel-view-caption').textContent='Visible side only. Damage and clearance are excluded.';
  }
  function details() {
    const part=record?.panels.find(p=>p.id===select.value);
    const inches=el('unit-in-btn').classList.contains('active');
    const unit=inches?'in':'cm', divisor=inches?2.54:1;
    el('panel-metrics').textContent=part?`Width ${(part.dimensions_cm.width/divisor).toFixed(1)} ${unit}\nLength ${(part.dimensions_cm.height/divisor).toFixed(1)} ${unit}\nUsable area ${part.area_cm2.toLocaleString()} cm²`:'No usable fabric in this panel.';
    label.value=record?.labels[select.value]||'';
    draw();
  }
  function prepare(id) {
    ++version;
    const switched=project!==id;
    project=id;busy=true;state=null;record=null;dirty=false;editing=false;
    screen.dataset.panelsLoading='true';
    if(switched){
      if(dialog.open)dialog.close();
      setView('pattern');
    }
    controls();
  }
  const current=(id,ticket)=>ticket===version&&project===id&&(!window.EcoWorkflowProject||window.EcoWorkflowProject.id()===id);
  async function open(id) {
    prepare(id);
    const ticket=version;
    screen.classList.add('hybrid-active');
    message.textContent='Loading garment parts…';
    el('pattern-view-panel').dataset.garmentId=id;
    window.EcoPatternView?.open(id);
    try {
      const value=await request(`/garments/${id}/panels`); const saved=value.confirmed||value.prediction;
      if(!saved)throw new Error('Generate panels before reviewing them');
      const keys=Object.keys(saved.labels);
      const [original,u,e,partMasks,images]=await Promise.all([load(saved.original_image_url),maskCanvas(saved.usable_url),maskCanvas(saved.excluded_url),
        Promise.all(keys.map(key=>maskCanvas(saved.mask_urls[key]))),Promise.all(saved.panels.map(p=>load(p.texture_url)))]);
      if(!current(id,ticket))return;
      state=value;record=structuredClone(saved);photo=original;usable=u;excluded=e;masks=Object.fromEntries(keys.map((key,i)=>[key,partMasks[i]]));textures=Object.fromEntries(saved.panels.map((p,i)=>[p.id,images[i]]));dirty=false;editing=false;
      if(!legacy)reviewBounds=fabricBounds(usable,excluded);
      select.replaceChildren();keys.forEach(key=>{const option=document.createElement('option');option.value=key;option.textContent=saved.labels[key];select.append(option);});
      const mode=saved.panels[0]?.measurement_mode;el('panel-provenance').textContent=({quick:'Estimated · standard size',accurate:'Calibrated · planar estimate',manual:'Manual · supplied dimensions'})[mode]||'Estimated';
      message.textContent=saved.metadata.boundary_note+(saved.metadata.geometric_fallback?' Geometric fallback used.':'')+(saved.metadata.dress_waist_estimated?' Waist division is estimated.':'')+' Verify folds, seams and grain before cutting.';
      details();
    } catch(error) { if(current(id,ticket)){message.textContent=error.message;message.closest('details').open=true;} }
    finally { if(current(id,ticket)){busy=false;delete screen.dataset.panelsLoading;controls();} }
  }
  const position=e=>{const r=view.getBoundingClientRect();return [(e.clientX-r.left)*view.width/r.width,(e.clientY-r.top)*view.height/r.height];};
  function paint(e) {
    if(!drawing||busy||!editing)return;
    const point=position(e), stroke=canvas(photo.width,photo.height), x=stroke.getContext('2d');
    x.strokeStyle=x.fillStyle='#fff';x.lineWidth=Number(el('panel-brush').value);x.lineCap=x.lineJoin='round';x.beginPath();x.moveTo(...(previous||point));x.lineTo(...point);x.stroke();x.beginPath();x.arc(...point,x.lineWidth/2,0,Math.PI*2);x.fill();
    x.globalCompositeOperation='destination-in';x.drawImage(usable,0,0);
    const binary=x.getImageData(0,0,stroke.width,stroke.height);for(let i=3;i<binary.data.length;i+=4)binary.data[i]=binary.data[i]>127?255:0;x.putImageData(binary,0,0);
    Object.entries(masks).forEach(([id,c])=>{const m=c.getContext('2d');m.globalCompositeOperation=id===select.value?'source-over':'destination-out';m.drawImage(stroke,0,0);m.globalCompositeOperation='source-over';});
    previous=point;changed();draw();
  }
  view.addEventListener('pointerdown',e=>{if(!editing||busy)return;e.preventDefault();view.setPointerCapture(e.pointerId);drawing=true;previous=null;paint(e);});
  view.addEventListener('pointermove',paint);
  ['pointerup','pointercancel','lostpointercapture'].forEach(name=>view.addEventListener(name,()=>{drawing=false;previous=null;}));
  select.addEventListener('change',details);
  label.addEventListener('input',()=>{if(!record)return;record.labels[select.value]=label.value;select.selectedOptions[0].textContent=label.value;changed();draw();});
  el('panel-edit').addEventListener('click',()=>{editing=!editing;controls();draw();});
  el('panel-reset').addEventListener('click',async()=>{
    if(!state||busy)return;
    const id=state.garment_id,ticket=version;
    busy=true;controls();
    try{
      await request(`/garments/${id}/panels/predict`,{});
      if(current(id,ticket))await open(id);
    }catch(error){if(current(id,ticket))message.textContent=error.message;}
    finally{if(current(id,ticket)){busy=false;controls();}}
  });
  async function confirmPanels(){
    if(!state||busy||!current(state.garment_id,version))return;
    const id=state.garment_id,ticket=version;
    const advance=()=>{
      if(screen.classList.contains('active-screen'))document.dispatchEvent(new CustomEvent('eco:show-recommendations',{detail:{garmentId:id}}));
    };
    if(!legacy&&representation==='pattern'){openFabric();return;}
    if(state.confirmed&&!dirty){
      if(dialog.open)dialog.close();
      advance();
      return;
    }
    if(representation==='pattern'){if(legacy)setView('cutting');else openFabric();return;}
    busy=true;controls();
    try {
      const encoded={};Object.entries(masks).forEach(([id,c])=>{const binary=canvas(c.width,c.height),x=binary.getContext('2d');x.fillStyle='#000';x.fillRect(0,0,c.width,c.height);x.drawImage(c,0,0);encoded[id]=binary.toDataURL('image/png');});
      const value=await request(`/garments/${id}/panels/confirm`,{prediction_id:state.prediction.id,masks:encoded,labels:record.labels,expected_confirmation_id:state.confirmed?.id||null,review_acknowledged:true});
      if(!current(id,ticket))return;
      state=value;record=value.confirmed;dirty=false;
      if(dialog.open)dialog.close();
      document.dispatchEvent(new CustomEvent('eco:panels-confirmed',{detail:{panels:record.panels}}));
      advance();
    }catch(error){
      if(current(id,ticket)){message.textContent=error.message;el('panel-dialog-status').textContent=error.message;message.closest('details').open=true;}
    }finally{
      if(current(id,ticket)){busy=false;controls();}
    }
  }
  el('panel-confirm').addEventListener('click',confirmPanels);
  el('panel-dialog-confirm').addEventListener('click',confirmPanels);
  ['unit-cm-btn','unit-in-btn'].forEach(id=>el(id).addEventListener('click',()=>{if(screen.classList.contains('hybrid-active'))details();}));
  window.EcoPanels={open,prepare,isConfirmed:id=>Boolean(state?.garment_id===id&&state.confirmed&&!dirty&&!busy)};
})();
