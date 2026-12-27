/* Four editable class masks; original pixels and server-side usable-area calculations. */
(() => {
  const el=id=>document.getElementById(id),screen=el('damage-screen'),editor=el('damage-editor'),ctx=editor.getContext('2d');
  const category=el('damage-class'),mode=el('damage-brush-mode'),ack=el('damage-ack'),button=el('damage-confirm'),message=el('damage-message');
  const request=(path,body)=>window.EcoSegmentation.request(path,body);
  let state=null,photo=null,alpha=null,layers={},busy=false,valid=false,confirmed=false,version=0,drawing=false,previous=null,timer;
  function layer(){const value=document.createElement('canvas');value.width=photo.naturalWidth;value.height=photo.naturalHeight;return value;}
  const endpoint=action=>`/garments/${state.garment_id}/damage${action?'/'+action:''}`;
  function controls(){screen.querySelectorAll('button,input,select').forEach(v=>v.disabled=busy);button.disabled=busy||!valid||!ack.checked||Boolean(confirmed&&state?.confirmed?.usable.visible_usable_area_cm2===0);el('damage-confirm-label').textContent=busy?'Saving…':confirmed?(state?.confirmed?.usable.visible_usable_area_cm2===0?'Inspection saved · no usable fabric':'Continue'):'Confirm inspection';}
  async function image(url){const r=await fetch(new URL(url,window.ECOSTITCH_API_BASE).href,{cache:'no-store'});if(!r.ok)throw new Error('Could not load inspection image');const object=URL.createObjectURL(await r.blob());try{const i=new Image();i.src=object;await i.decode();return i;}finally{URL.revokeObjectURL(object);}}
  function draw(){
    if(!photo)return;ctx.clearRect(0,0,editor.width,editor.height);ctx.drawImage(photo,0,0,editor.width,editor.height);
    const combined=layer(),context=combined.getContext('2d',{willReadFrequently:true});context.globalCompositeOperation='lighten';Object.values(layers).forEach(v=>context.drawImage(v,0,0));
    const pixels=context.getImageData(0,0,combined.width,combined.height);
    for(let i=0;i<pixels.data.length;i+=4){const active=pixels.data[i]>127;pixels.data[i]=255;pixels.data[i+1]=65;pixels.data[i+2]=65;pixels.data[i+3]=active?135:0;}
    context.putImageData(pixels,0,0);ctx.drawImage(combined,0,0,editor.width,editor.height);
  }
  function payload(){return {prediction_id:state.prediction.id,masks:Object.fromEntries(Object.entries(layers).map(([name,c])=>[name,c.toDataURL('image/png')])),clearance_cm:Number(el('damage-clearance').value),review_acknowledged:ack.checked,expected_confirmation_id:state.confirmed?.id||null};}
  function result(value){el('damage-results').textContent=`Visible usable fabric: ${value.visible_usable_area_cm2.toFixed(1)} cm² · Excluded with clearance: ${value.excluded_with_clearance_cm2.toFixed(1)} cm². ${value.measurement_mode==='quick'?'Approximate size-template scale.':'Uses the confirmed measurement scale.'}`;}
  async function preview(ticket){try{const value=await request(endpoint('preview'),payload());if(ticket!==version)return;valid=true;result(value);}catch(error){if(ticket===version){valid=false;message.textContent=error.message;}}finally{if(ticket===version)controls();}}
  function changed(){confirmed=false;valid=false;ack.checked=false;const ticket=++version;clearTimeout(timer);controls();el('damage-results').textContent='Recalculating usable fabric…';timer=setTimeout(()=>preview(ticket),300);}
  async function display(value,ticket){
    const selected=value.confirmed||value.prediction;
    const [original,garment]=await Promise.all([image(value.original_image_url),image(value.garment_mask_url)]);
    const loaded=await Promise.all(Object.entries(selected.mask_urls).map(async([name,url])=>[name,await image(url)]));
    if(ticket!==version)return;state=value;photo=original;layers={};alpha=layer();const a=alpha.getContext('2d');a.drawImage(garment,0,0);const pixels=a.getImageData(0,0,alpha.width,alpha.height);for(let i=0;i<pixels.data.length;i+=4)pixels.data[i+3]=pixels.data[i]>127?255:0;a.putImageData(pixels,0,0);
    loaded.forEach(([name,image])=>{const c=layer();c.getContext('2d').drawImage(image,0,0);layers[name]=c;});
    const scale=Math.min(1,1000/Math.max(photo.naturalWidth,photo.naturalHeight));editor.width=Math.round(photo.naturalWidth*scale);editor.height=Math.round(photo.naturalHeight*scale);
    category.replaceChildren();value.classes.forEach(name=>{const option=document.createElement('option');option.value=name;option.textContent=name.replaceAll('_',' ');category.append(option);});
    category.value=Object.keys(selected.mask_urls)[0]||value.classes[0];el('damage-clearance').value=value.confirmed?.usable.clearance_cm??.5;ack.checked=Boolean(value.confirmed);confirmed=Boolean(value.confirmed);
    message.textContent=value.prediction.available?`${value.prediction.detections.length} AI suspicions. Inspect the whole garment; a clean result is not a guarantee.`:'AI inspection unavailable. Add damage manually and explicitly confirm your review.';
    draw();valid=false;if(value.confirmed){valid=true;result(value.confirmed.usable);}else await preview(ticket);
  }
  async function open(id,regenerate=false){const ticket=++version;clearTimeout(timer);busy=true;valid=false;confirmed=false;controls();message.textContent='Inspecting visible fabric…';try{let value=await request(`/garments/${id}/damage`);if(!value.prediction||regenerate)value=await request(`/garments/${id}/damage/predict`,{});if(ticket===version)await display(value,ticket);}catch(error){if(ticket===version)message.textContent=error.message;}finally{if(ticket===version){busy=false;controls();}}}
  function point(event){const box=editor.getBoundingClientRect();return [(event.clientX-box.left)*photo.naturalWidth/box.width,(event.clientY-box.top)*photo.naturalHeight/box.height];}
  function stroke(event){if(!drawing||busy)return;const p=point(event),names=mode.value==='erase_all'?Object.keys(layers):[category.value];for(const name of names){layers[name]||=layer();const c=layers[name].getContext('2d');c.globalCompositeOperation='source-over';c.strokeStyle=c.fillStyle=mode.value==='add'?'white':'black';c.lineWidth=photo.naturalWidth*Number(el('damage-brush-size').value)/100;c.lineCap='round';c.beginPath();c.moveTo(...previous);c.lineTo(...p);c.stroke();c.beginPath();c.arc(...p,c.lineWidth/2,0,Math.PI*2);c.fill();c.globalCompositeOperation='destination-in';c.drawImage(alpha,0,0);c.globalCompositeOperation='source-over';}previous=p;draw();changed();}
  editor.addEventListener('pointerdown',event=>{if(!state||!photo||busy||event.button!==0)return;event.preventDefault();drawing=true;previous=point(event);editor.setPointerCapture(event.pointerId);stroke(event);});editor.addEventListener('pointermove',stroke);
  for(const event of ['pointerup','pointercancel','lostpointercapture'])editor.addEventListener(event,()=>drawing=false);
  el('damage-clearance').addEventListener('change',changed);ack.addEventListener('change',controls);
  el('damage-clear').addEventListener('click',()=>{layers={};draw();changed();});
  el('damage-reset').addEventListener('click',async()=>{if(!state)return;const ticket=++version;busy=true;controls();try{await display({...state,confirmed:null},ticket);}catch(error){message.textContent=error.message;}finally{if(ticket===version){busy=false;controls();}}});
  el('damage-regenerate').addEventListener('click',()=>{if(state)open(state.garment_id,true);});
  button.addEventListener('click',async()=>{if(busy||!valid||!ack.checked)return;if(confirmed){document.dispatchEvent(new CustomEvent('eco:damage-confirmed'));return;}const ticket=++version;busy=true;controls();let advance=false;try{const value=await request(endpoint('confirm'),payload());if(ticket===version){state=value;confirmed=true;advance=value.confirmed.usable.visible_usable_area_cm2>0;result(value.confirmed.usable);if(!advance)message.textContent="Inspection saved. No visible usable fabric remains; correct the damage review if needed.";}}catch(error){if(ticket===version){valid=false;message.textContent=error.message;}}finally{if(ticket===version){busy=false;controls();}}if(advance&&ticket===version)document.dispatchEvent(new CustomEvent('eco:damage-confirmed'));});
  window.EcoDamage={open,isConfirmed:id=>Boolean(state?.garment_id===id&&confirmed&&valid&&!busy)};
})();
