/* Appearance estimates only; a human selection is always required. */
(() => {
  const el=id=>document.getElementById(id),screen=el('fabric-screen'),select=el('fabric-selection'),button=el('fabric-confirm'),message=el('fabric-message');
  const labels={cotton:'Cotton',cotton_mixed:'Cotton blend',denim:'Denim',polyester:'Polyester',silk:'Silk',viscose:'Viscose',wool:'Wool',unknown:'Uncertain / unknown'};
  const request=(path,body)=>window.EcoSegmentation.request(path,body);
  let state=null,busy=false,confirmed=false,version=0,photoUrl=null;
  function controls(){screen.querySelectorAll('button,select').forEach(v=>v.disabled=busy);button.disabled=busy||!state?.prediction||!select.value;el('fabric-confirm-label').textContent=busy?'Saving…':confirmed?'Continue to panels':'Confirm fabric';}
  function changed(){confirmed=false;screen.querySelectorAll('[data-fabric]').forEach(v=>{const active=v.dataset.fabric===select.value;v.classList.toggle('selected',active);v.setAttribute('aria-pressed',String(active));});controls();}
  async function open(id,regenerate=false){
    const ticket=++version;busy=true;confirmed=false;state=null;controls();message.textContent='Estimating fabric appearance…';el('fabric-candidates').replaceChildren();
    try{
      let value=await request(`/garments/${id}/fabric`);
      if(!value.prediction||regenerate)value=await request(`/garments/${id}/fabric/predict`,{});
      const response=await fetch(new URL(value.original_image_url,window.ECOSTITCH_API_BASE).href,{cache:'no-store'});
      if(!response.ok)throw new Error('Could not load the original garment image');
      const url=URL.createObjectURL(await response.blob());
      if(ticket!==version){URL.revokeObjectURL(url);return;}
      if(photoUrl)URL.revokeObjectURL(photoUrl);photoUrl=url;el('fabric-image').src=url;state=value;
      select.replaceChildren();const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Choose fabric appearance';select.append(placeholder);
      [...value.classes,'unknown'].forEach(name=>{const option=document.createElement('option');option.value=name;option.textContent=labels[name]||name;select.append(option);});
      value.prediction.top_three.forEach(({fabric,score},index)=>{
        const card=document.createElement('button');card.type='button';card.dataset.fabric=fabric;card.className='fabric-candidate';
        const name=document.createElement('strong'),number=document.createElement('span');name.textContent=`${index+1}. ${labels[fabric]}`;number.textContent=`${(score*100).toFixed(1)}% model score`;card.append(name,number);
        card.addEventListener('click',()=>{select.value=fabric;changed();});el('fabric-candidates').append(card);
      });
      select.value=value.confirmed?.selection||value.prediction.top_three[0]?.fabric||'';changed();confirmed=Boolean(value.confirmed);
      message.textContent=value.prediction.warning+(value.prediction.review_suggested&&value.prediction.available?' The model is uncertain; manual selection or unknown is welcome.':'');
    }catch(error){if(ticket===version)message.textContent=error.message;}
    finally{if(ticket===version){busy=false;controls();}}
  }
  select.addEventListener('change',changed);
  el('fabric-regenerate').addEventListener('click',()=>{if(state)open(state.garment_id,true);});
  button.addEventListener('click',async()=>{
    if(!state?.prediction||busy||!select.value)return;
    if(confirmed){document.dispatchEvent(new CustomEvent('eco:fabric-confirmed'));return;}
    const ticket=++version;busy=true;controls();let advance=false;
    try{const value=await request(`/garments/${state.garment_id}/fabric/confirm`,{prediction_id:state.prediction.id,selection:select.value,review_acknowledged:true,expected_confirmation_id:state.confirmed?.id||null});if(ticket===version){state=value;confirmed=true;advance=true;}}
    catch(error){if(ticket===version)message.textContent=error.message;}
    finally{if(ticket===version){busy=false;controls();}}
    if(advance&&ticket===version)document.dispatchEvent(new CustomEvent('eco:fabric-confirmed'));
  });
  window.EcoFabric={open,isConfirmed:id=>Boolean(state?.garment_id===id&&confirmed&&!busy)};
})();
