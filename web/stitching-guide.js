/* No inference on navigation; only explicit guide buttons issue POST requests. */
(() => {
  const el=id=>document.getElementById(id),request=(path,body)=>window.EcoSegmentation.request(path,body);
  let key='',garment=null,version=0,busy=false;
  const section=el('stitching-section');
  function controls(){el('stitching-stored').disabled=el('stitching-personalize').disabled=busy;}
  function list(id,values){const parent=el(id);parent.replaceChildren();values.forEach(value=>{const item=document.createElement('li');item.textContent=value;parent.append(item);});}
  function show(value){
    const record=value.guide;if(!record){el('stitching-output').hidden=true;el('stitching-status').textContent='Choose a stored guide, or request local personalization.';return;}
    const guide=record.guide;el('stitching-output').hidden=false;
    const reasons={ollama_unavailable:'Ollama is unavailable',model_missing:'Qwen3-1.7B is not installed',insufficient_available_memory:'available RAM is too low',
      heavy_inference_busy:'another model is working',timeout:'the local model timed out',invalid_guide_selection:'the model output failed validation',invalid_or_failed_response:'the local model response failed validation',prompt_budget_exceeded:'the project exceeds the small-model prompt budget'};
    el('stitching-status').textContent=(record.method==='qwen3_reviewed_selection'?'Locally personalized from reviewed wording':'Stored reviewed guide')+
      (value.cached?' · cached':'')+(record.fallback_reason?' · '+(reasons[record.fallback_reason]||'local personalization unavailable'):'');
    el('stitching-title').textContent=guide.title;
    list('stitching-materials',guide.materials);list('stitching-tools',guide.tools);list('stitching-preparation',guide.preparation);
    list('stitching-tips',guide.fabric_tips);list('stitching-limitations',guide.limitations);
    const rows=el('stitching-panels');rows.replaceChildren();
    guide.locked_project.panels.forEach(p=>{const row=document.createElement('li');
      row.textContent=`${p.id} · ${p.name} × ${p.quantity} — cut ${p.cut_width_cm} × ${p.cut_height_cm} cm; edge allowance ${p.seam_allowance_cm} cm`;rows.append(row);});
    const steps=el('stitching-steps');steps.replaceChildren();
    guide.steps.forEach(step=>{const item=document.createElement('li'),title=document.createElement('strong'),text=document.createElement('p');
      title.textContent=step.title+' · '+step.panels.join(', ');text.textContent=step.instruction;item.append(title,text);steps.append(item);});
  }
  async function setProject(id,confirmed,cuttingId){
    const next=JSON.stringify([id,confirmed,cuttingId]);if(next===key)return;key=next;
    const ticket=++version;garment=id;section.hidden=!confirmed;el('stitching-output').hidden=true;busy=false;controls();
    if(!confirmed)return;
    el('stitching-status').textContent='Loading saved guide…';
    try{const value=await request(`/garments/${id}/stitching-guide`);if(ticket!==version)return;
      el('stitching-setup').textContent=value.setup;show(value);
    }catch(error){if(ticket===version)el('stitching-status').textContent=error.message;}
  }
  async function generate(personalize){
    if(busy||!garment||section.hidden)return;busy=true;controls();const ticket=version;
    el('stitching-status').textContent=personalize?'Checking local Qwen and available memory…':'Preparing the stored guide…';
    try{const value=await request(`/garments/${garment}/stitching-guide`,{personalize});if(ticket!==version)return;
      el('stitching-setup').textContent=value.setup;show(value);
    }catch(error){if(ticket===version)el('stitching-status').textContent=error.message;}
    finally{if(ticket===version){busy=false;controls();}}
  }
  el('stitching-stored').addEventListener('click',()=>generate(false));
  el('stitching-personalize').addEventListener('click',()=>generate(true));
  window.EcoStitching={setProject};
})();
