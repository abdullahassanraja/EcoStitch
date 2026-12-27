/* Revision-bound photograph layouts and real-patch previews. */
(() => {
  const el=id=>document.getElementById(id),request=(path,body)=>window.EcoSegmentation.request(path,body);
  let garment=null,product=null,record=null,ticket=0,busy=false,urls=[],confirmed=false;
  const message=text=>el('cutting-status').textContent=text;
  function controls(){
    window.EcoStitching?.setProject(garment,Boolean(confirmed&&!busy),record?.id||null);
    ['cutting-generate','cutting-alternate','cutting-apply','cutting-confirm','cutting-pdf'].forEach(id=>el(id).disabled=busy);
    el('cutting-apply').disabled=busy||!record;
    el('cutting-confirm').disabled=busy||!record||confirmed;
    el('cutting-pdf').disabled=busy||!confirmed;
    el('cutting-pdf').textContent=record?.full_size_patterns?'Download calibrated cutting PDF':'Download estimated review PDF';
    el('cutting-confirm').textContent=confirmed?'Cutting review saved ✓':'Confirm cutting review';
    el('cutting-adjustments').hidden=!record;
  }
  async function image(id,path){
    const response=await fetch(new URL(path,window.ECOSTITCH_API_BASE).href,{cache:'no-store'});
    if(!response.ok)throw Error('Could not load an owned cutting preview image');
    return {id,url:URL.createObjectURL(await response.blob())};
  }
  function selectPiece(){
    const p=record?.patches.find(p=>p.piece_id===el('cutting-piece').value);if(!p)return;
    el('cutting-stock').value=p.stock_id;el('cutting-x').value=p.x_cm.toFixed(2);el('cutting-y').value=p.y_cm.toFixed(2);el('cutting-rotate').checked=p.rotated;
  }
  async function show(value,currentTicket){
    const next=value.preview;if(!next)return;
    if(next.product_id!==product.id || next.garment_id&&next.garment_id!==garment){message('No current preview matches this selection. Generate a new cutting preview.');return;}
    const results=await Promise.allSettled([image('cutting-photo',next.assets.overlay_url),image('cutting-patches',next.assets.patch_sheet_url),image('cutting-mockup',next.assets.mockup_url)]);
    const loaded=results.filter(p=>p.status==='fulfilled').map(p=>p.value);
    const failure=results.find(p=>p.status==='rejected');
    if(failure){loaded.forEach(p=>URL.revokeObjectURL(p.url));throw failure.reason;}
    if(currentTicket!==ticket){loaded.forEach(p=>URL.revokeObjectURL(p.url));return;}
    urls.forEach(URL.revokeObjectURL);urls=loaded.map(p=>p.url);
    loaded.forEach(p=>{el(p.id).src=p.url;el(p.id).hidden=false;});
    record=next;confirmed=value.confirmed;
    el('cutting-provenance').textContent=next.scale_note+' '+next.note;
    const pieces=el('cutting-piece');pieces.replaceChildren();
    next.patches.forEach(p=>{const option=document.createElement('option');option.value=p.piece_id;option.textContent='P'+p.piece_id+' · '+p.name;pieces.append(option);});
    const stocks=el('cutting-stock');stocks.replaceChildren();
    next.available_stocks.forEach(s=>{const option=document.createElement('option');option.value=s.id;option.textContent=s.id+' · '+s.name;stocks.append(option);});
    selectPiece();message(confirmed?'Saved cutting review.':'Review the photograph placements, extracted panels and illustrative product.');controls();
  }
  async function generate(alternate=false,placements=null){
    if(busy||!garment)return;busy=true;controls();const currentTicket=ticket;
    message('Validating source geometry, extracting real fabric and rendering…');
    try{
      const value=await request(`/garments/${garment}/cutting-review`,{alternate,placements,expected_preview_id:record?.id||null});
      if(currentTicket===ticket)await show(value,currentTicket);
    }catch(error){if(currentTicket===ticket)message(error.message+' The last valid saved layout is preserved.');}
    finally{if(currentTicket===ticket){busy=false;controls();}}
  }
  async function open(id,selected){
    const currentTicket=++ticket;garment=id;product=selected;record=null;confirmed=false;busy=true;
    urls.forEach(URL.revokeObjectURL);urls=[];
    ['cutting-photo','cutting-patches','cutting-mockup'].forEach(id=>{el(id).hidden=true;el(id).removeAttribute('src');});
    el('cutting-provenance').textContent='';controls();message('Loading the current cutting review…');
    try{const value=await request(`/garments/${id}/cutting-review`);if(currentTicket!==ticket)return;
      if(value.preview)await show(value,currentTicket);
      else message('Choose Generate cutting preview to validate photograph placements and render actual fabric.');
    }catch(error){if(currentTicket===ticket)message(error.message);}
    finally{if(currentTicket===ticket){busy=false;controls();}}
  }
  el('cutting-generate').addEventListener('click',()=>generate());
  el('cutting-alternate').addEventListener('click',()=>generate(true));
  el('cutting-piece').addEventListener('change',selectPiece);
  el('cutting-apply').addEventListener('click',()=>{
    const placements=record.patches.map(p=>({piece_id:p.piece_id,stock_id:p.stock_id,x_cm:p.x_cm,y_cm:p.y_cm,rotated:p.rotated}));
    const p=placements.find(p=>p.piece_id===el('cutting-piece').value);
    p.stock_id=el('cutting-stock').value;p.x_cm=Number(el('cutting-x').value);p.y_cm=Number(el('cutting-y').value);p.rotated=el('cutting-rotate').checked;
    return generate(false,placements);
  });
  el('cutting-confirm').addEventListener('click',async()=>{
    if(!record||busy)return;busy=true;controls();const currentTicket=ticket;
    try{const value=await request(`/garments/${garment}/cutting-review/confirm`,{preview_id:record.id,review_acknowledged:true});
      if(currentTicket===ticket){confirmed=value.confirmed;message('Cutting review saved. Verify physical dimensions and grain before cutting.');}}
    catch(error){if(currentTicket===ticket)message(error.message);}finally{if(currentTicket===ticket){busy=false;controls();}}
  });
  el('cutting-pdf').addEventListener('click',async()=>{
    if(!record||busy||!confirmed)return;busy=true;controls();const currentTicket=ticket,productId=product.id;
    try{const paper=el('cutting-paper').value;const response=await fetch(new URL(`/garments/${garment}/cutting-pattern.pdf?paper=${paper}`,window.ECOSTITCH_API_BASE).href);
      if(!response.ok){const value=await response.json();throw Error(value.detail||'Export unavailable');}
      const blob=await response.blob();if(currentTicket!==ticket)return;
      const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=`ecostitch-${productId}-${paper}.pdf`;link.click();setTimeout(()=>URL.revokeObjectURL(url),60000);
    }catch(error){if(currentTicket===ticket)message(error.message);}finally{if(currentTicket===ticket){busy=false;controls();}}
  });
  window.EcoCutting={open};
})();
