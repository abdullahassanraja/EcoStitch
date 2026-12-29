/* Landmark edits stay in original pixels; all measurement calculations run on the server. */
(() => {
  const el=id=>document.getElementById(id), screen=el('measurements-screen');
  const canvas=el('landmark-editor'),ctx=canvas.getContext('2d'),mode=el('measurement-mode');
  const size=el('measurement-size');
  const status=el('measurement-message'),confirm=el('measurement-confirm'),selection=el('landmark-selection');
  let state=null,points=[],photo=null,result=null,selected=0,dragging=false,busy=false,version=0,timer;
  let previewValid=false,confirmed=false;
  const request=(path,body)=>window.EcoSegmentation.request(path,body);
  const endpoint=action=>`/garments/${state.garment_id}/measurements${action?'/'+action:''}`;
  el('measurement-marker').href=window.ECOSTITCH_API_BASE+'/measurement-marker.svg';
  el('measurement-marker').addEventListener('click',async event=>{
    event.preventDefault();
    try{
      const response=await fetch(el('measurement-marker').href);
      if(!response.ok)throw new Error('Marker download failed. Please retry.');
      const url=URL.createObjectURL(await response.blob()),link=document.createElement('a');
      link.href=url;link.download='ecostitch-5cm-marker.svg';document.body.append(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }catch(error){status.textContent=error.message;}
  });
  function controls(){
    screen.querySelectorAll('button,input,select').forEach(control=>control.disabled=busy);
    confirm.disabled=busy||!previewValid;
    el('measurement-confirm-label').textContent=busy&&state?'Working…':'Continue';
  }
  function coordinates(){
    selection.value=String(selected);
    el('landmark-x').value=points[selected]?.x.toFixed(1)||'';
    el('landmark-y').value=points[selected]?.y.toFixed(1)||'';
  }
  function draw(){
    if(!photo)return;
    ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(photo,0,0,canvas.width,canvas.height);
    const sx=canvas.width/photo.naturalWidth,sy=canvas.height/photo.naturalHeight;
    for(const part of result?.parts||[]){
      ctx.strokeStyle='#caff00';ctx.lineWidth=1.5;
      for(const poly of part.polygons_px){if(!poly.length)continue;ctx.beginPath();poly.forEach(([x,y],i)=>i?ctx.lineTo(x*sx,y*sy):ctx.moveTo(x*sx,y*sy));ctx.closePath();ctx.stroke();}
    }
    points.forEach((p,i)=>{ctx.beginPath();ctx.arc(p.x*sx,p.y*sy,i===selected?11:9,0,Math.PI*2);ctx.fillStyle=p.source==='geometric'?'#ffd27c':'#ceff00';ctx.fill();ctx.strokeStyle='#101313';ctx.lineWidth=2;ctx.stroke();ctx.fillStyle='#101313';ctx.font='bold 10px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(String(i+1),p.x*sx,p.y*sy);});
  }
  function showResults(value){
    result=value;
    const container=el('measurement-results');container.replaceChildren();
    const basis=document.createElement('p');basis.className='measurement-basis';
    basis.textContent=mode.value==='quick'?`Approximate · size ${value.calibration.template_size} template`:mode.value==='manual'?'Manual scale · region geometry estimated':'Calibrated planar estimate · physical accuracy unverified';container.append(basis);
    const list=document.createElement('dl');
    for(const [key,number] of Object.entries(value.dimensions_cm)){
      const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=key.replace(/_cm$/,'').replaceAll('_',' ');dd.textContent=number.toFixed(1)+' cm';list.append(dt,dd);
    }
    const dt=document.createElement('dt'),dd=document.createElement('dd');dt.className=dd.className='measurement-total';dt.textContent='Visible fabric area';dd.textContent=value.visible_area_cm2.toFixed(1)+' cm²';list.append(dt,dd);container.append(list);draw();
  }
  function payload(){
    return {prediction_id:state.prediction.id,points:points.map(({name,x,y})=>({name,x,y})),mode:mode.value,
      size_label:mode.value==='quick'?size.value:null,
      manual:mode.value==='manual'?{width_cm:Number(el('measurement-width').value),height_cm:Number(el('measurement-height').value)}:null,
      plane_confirmed:el('measurement-plane').checked,expected_confirmation_id:state.confirmed?.id||null};
  }
  async function preview(ticket){
    try{
      const value=await request(endpoint('preview'),payload());
      if(ticket!==version)return;
      points=value.points;previewValid=true;showResults(value.measurements);coordinates();
      const count=points.filter(p=>p.source==='geometric').length;
      status.textContent=count?`${count} geometric anchors need review. Drag points to correct them.`:'Review the anchors and dimensions before confirming.';
    }catch(error){if(ticket===version){previewValid=false;result=null;el('measurement-results').replaceChildren();status.textContent=error.message;draw();}}
    finally{if(ticket===version)controls();}
  }
  function changed(){
    confirmed=false;previewValid=false;result=null;clearTimeout(timer);const ticket=++version;controls();draw();
    el('measurement-results').replaceChildren();
    status.textContent='Updating measurements…';timer=setTimeout(()=>preview(ticket),250);
  }
  async function open(id){
    const ticket=++version;clearTimeout(timer);state=null;points=[];photo=null;result=null;confirmed=false;previewValid=false;busy=true;
    ctx.clearRect(0,0,canvas.width,canvas.height);el('measurement-results').replaceChildren();selection.replaceChildren();status.textContent='Detecting garment anchors…';controls();
    try{
      let value=await request(`/garments/${id}/measurements`);
      if(!value.prediction)value=await request(`/garments/${id}/measurements/predict`,{});
      const response=await fetch(new URL(value.original_image_url,window.ECOSTITCH_API_BASE).href,{cache:'no-store'});
      if(!response.ok)throw new Error('Could not load the original garment photo');
      const url=URL.createObjectURL(await response.blob());const image=new Image();
      try{image.src=url;await image.decode();}finally{URL.revokeObjectURL(url);}
      if(ticket!==version)return;
      state=value;photo=image;const source=value.confirmed||value.prediction;points=structuredClone(source.points);selected=0;
      const scale=Math.min(1,1000/Math.max(image.naturalWidth,image.naturalHeight));canvas.width=Math.round(image.naturalWidth*scale);canvas.height=Math.round(image.naturalHeight*scale);
      points.forEach((p,i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=`${i+1}. ${p.name.replaceAll('_',' ')}${p.source==='geometric'?' · estimated':''}`;selection.append(option);});
      mode.value=value.confirmed?.measurements.mode||'quick';
      size.replaceChildren(...value.available_sizes.map(label => new Option(label, label)));
      size.value=value.size_label;
      const manual=value.confirmed?.measurements.calibration.manual_dimensions;
      el('measurement-width').value=manual?.width_cm||'';el('measurement-height').value=manual?.height_cm||'';
      el('measurement-plane').checked=Boolean(value.confirmed?.measurements.calibration.plane_confirmed);
      modeFields();coordinates();draw();
      const calibration=value.confirmed?.measurements.calibration;
      const needsMaxiUpdate=calibration?.template_garment_type==='maxi_dress'&&calibration.template_scope!=='full_dress';
      if(value.confirmed&&!needsMaxiUpdate){confirmed=true;previewValid=true;showResults(value.confirmed.measurements);status.textContent='Saved confirmation. Continue or correct the anchors.';}
      else await preview(ticket);
    }catch(error){if(ticket===version)status.textContent=error.message;}
    finally{if(ticket===version){busy=false;controls();}}
  }
  function modeFields(){el('measurement-quick').hidden=mode.value!=='quick';el('measurement-manual').hidden=mode.value!=='manual';el('measurement-calibration').hidden=mode.value!=='accurate';}
  mode.addEventListener('change',()=>{modeFields();changed();});
  for(const id of ['measurement-size','measurement-width','measurement-height','measurement-plane'])el(id).addEventListener('change',changed);
  selection.addEventListener('change',()=>{selected=Number(selection.value);coordinates();draw();});
  for(const [id,key] of [['landmark-x','x'],['landmark-y','y']])el(id).addEventListener('change',()=>{if(points[selected]){points[selected][key]=Number(el(id).value);coordinates();changed();}});
  el('measurement-reset').addEventListener('click',()=>{if(state){points=structuredClone(state.prediction.points);coordinates();changed();}});
  function position(event){const r=canvas.getBoundingClientRect();return {x:(event.clientX-r.left)*photo.naturalWidth/r.width,y:(event.clientY-r.top)*photo.naturalHeight/r.height};}
  canvas.addEventListener('pointerdown',event=>{
    if(!photo||busy||event.button!==0)return;
    const p=position(event);const index=points.reduce((best,v,i)=>Math.hypot(v.x-p.x,v.y-p.y)<Math.hypot(points[best].x-p.x,points[best].y-p.y)?i:best,0);
    const r=canvas.getBoundingClientRect();if(Math.hypot(points[index].x-p.x,points[index].y-p.y)>25*photo.naturalWidth/r.width)return;
    event.preventDefault();selected=index;dragging=true;canvas.setPointerCapture(event.pointerId);coordinates();draw();
  });
  canvas.addEventListener('pointermove',event=>{if(!dragging||busy)return;const p=position(event);points[selected].x=Math.max(0,Math.min(photo.naturalWidth-1,p.x));points[selected].y=Math.max(0,Math.min(photo.naturalHeight-1,p.y));coordinates();changed();});
  for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,()=>{dragging=false;});
  function continueToDamage(){
    document.dispatchEvent(new CustomEvent('eco:measurements-confirmed', {detail:{garmentId:state.garment_id,sizeLabel:state.size_label}}));
  }
  confirm.addEventListener('click',async()=>{
    if(busy||!previewValid)return;
    if(confirmed){continueToDamage();return;}
    const ticket=++version;busy=true;controls();let advance=false;
    try{const value=await request(endpoint('confirm'),payload());if(ticket===version){state=value;confirmed=true;advance=true;status.textContent='Measurements saved.';}}
    catch(error){if(ticket===version){previewValid=false;status.textContent=error.message;}}
    finally{if(ticket===version){busy=false;controls();}}
    if(advance&&ticket===version)continueToDamage();
  });
  document.addEventListener('eco:segmentation-changed',event=>{if(state?.garment_id===event.detail.garment_id&&state.segmentation_confirmation_id!==event.detail.confirmed?.id){++version;clearTimeout(timer);confirmed=false;previewValid=false;state=null;}});
  window.EcoMeasurements={open,isConfirmed:id=>Boolean(state?.garment_id===id&&confirmed&&!busy&&previewValid)};
})();
