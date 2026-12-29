/* Display the stored sewing instructions after cutting review. */
(() => {
  const el=id=>document.getElementById(id);
  let key='',version=0;
  const section=el('stitching-section');
  el('open-stitching-guide').addEventListener('click',()=>{
    if(!section.hidden&&!section.open)section.showModal();
  });
  function list(id,values){const parent=el(id);parent.replaceChildren();values.forEach(value=>{const item=document.createElement('li');item.textContent=value;parent.append(item);});}
  function show(guide){
    el('stitching-output').hidden=false;
    el('stitching-status').textContent='';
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
    const ticket=++version;section.hidden=!confirmed;el('stitching-output').hidden=true;
    if(!confirmed&&section.open)section.close();
    if(!confirmed)return;
    el('stitching-status').textContent='Loading stitching guide…';
    try{const guide=await window.EcoSegmentation.request(`/garments/${id}/stitching-guide/stored`);
      if(ticket===version)show(guide);
    }catch(error){if(ticket===version)el('stitching-status').textContent=error.message;}
  }
  window.EcoStitching={setProject};
})();
