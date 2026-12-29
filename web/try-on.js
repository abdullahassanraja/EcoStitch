/* Optional studio: photos leave this app only after explicit form consent. */
(() => {
  let initialized=false;
  function init(){
    if(initialized)return;initialized=true;
    const el=id=>document.getElementById(id),screen=el('tryon-screen'),api=window.ECOSTITCH_API_BASE;
    const isOpen=()=>screen.classList.contains('active-screen');
    let current=null,timer=null,busy=false,serial=0,projects=[],urls=[],tipTimer=null,tipIndex=0;
    const uploadUrls={person:null,product:null};
    const tips=[
      'Check the care label before washing or pressing a garment.',
      'Repairing a loose seam can help keep a garment useful for longer.',
      'Wash similar colours together to help avoid dye transfer.',
      'A small patch can turn a worn area into a design detail.',
      'Try a fresh styling combination before buying something new.',
      'Test unfamiliar cleaning methods on a hidden area first.',
      'Air-drying can be gentler on some fabrics. Follow their care instructions.'
    ];
    const entry=el('btn-open-tryon');
    const previewDialog=el('tryon-project-preview');
    const title=el('tryon-preview-title'),nameForm=el('tryon-name-form'),nameInput=el('tryon-name');
    const editName=el('tryon-edit-name'),previewMeta=el('tryon-preview-meta'),previewDelete=el('tryon-preview-delete');
    const projectName=job=>job.project_name||'Try-on project';
    function nameEditing(active){
      nameForm.hidden=!active;title.hidden=active;editName.hidden=active||current?.status!=='completed';
    }
    editName.onclick=()=>{nameInput.value=projectName(current);nameEditing(true);nameInput.focus();nameInput.select();};
    el('tryon-cancel-name').onclick=()=>{nameEditing(false);editName.focus();};
    nameForm.addEventListener('submit',async event=>{
      event.preventDefault();
      const id=current?.id,name=nameInput.value.trim();
      if(!id||!name)return;
      nameInput.disabled=true;
      try{
        const job=await request('/try-on/jobs/'+id+'/name',{name},'PUT');
        if(!previewDialog.open||current?.id!==id)return;
        current=job;title.textContent=projectName(job);nameEditing(false);editName.focus();status('');
        await history();
      }catch(error){if(previewDialog.open&&current?.id===id)status(error.message);}
      finally{nameInput.disabled=false;}
    });
    el('tryon-preview-close').onclick=()=>previewDialog.close();
    previewDelete.onclick=async()=>{
      const job=current;
      if(!job||busy||!confirm('Delete this project and its local photos?'))return;
      previewDelete.disabled=true;
      try{
        await request('/try-on/inputs/'+job.input_id,undefined,'DELETE');
        if(previewDialog.open&&current?.id===job.id)previewDialog.close();
        await history();
      }catch(error){status(error.message);}
      finally{previewDelete.disabled=false;}
    };
    previewDialog.addEventListener('close',()=>{
      el('tryon-result-home').append(el('tryon-result'));
      if(!busy){
        ++serial;
        current=null;
        clearImages();
        controls();
      }
    });
    async function request(path,body,method){
      const response=await fetch(api+path,{method:method||(body?'POST':'GET'),credentials:'include',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(30000)});
      const data=await response.json();if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'The try-on request could not be completed');return data;
    }
    function status(text){el(previewDialog.open?'tryon-preview-status':'tryon-status').textContent=text;}
    function waiting(active){
      el('tryon-waiting').hidden=!active;
      if(active&&tipTimer===null){
        tipIndex=0;el('tryon-wait-tip').textContent=tips[0];
        tipTimer=setInterval(()=>{tipIndex=(tipIndex+1)%tips.length;el('tryon-wait-tip').textContent=tips[tipIndex];},6500);
      }else if(!active&&tipTimer!==null){clearInterval(tipTimer);tipTimer=null;}
    }
    function controls(){
      el('tryon-form').querySelectorAll('input,select,button').forEach(n=>n.disabled=busy);
      el('tryon-save').disabled=el('tryon-download').disabled=current?.status!=='completed';
      el('tryon-generate').textContent=busy?'Doing magic for you…':'Do the magic ✨';
      ['person','product'].forEach(kind=>el('tryon-'+kind+'-zone').setAttribute('aria-disabled',String(busy)));
      waiting(busy&&isOpen());
    }
    function clearImages(){urls.forEach(url=>URL.revokeObjectURL(url));urls=[];['tryon-before','tryon-garment-result','tryon-after'].forEach(id=>{el(id).hidden=true;el(id).removeAttribute('src');});}
    async function displayImage(id,path,ticket){
      const response=await fetch(api+path,{credentials:'include',signal:AbortSignal.timeout(30000)});if(!response.ok)throw Error('Private image unavailable');
      const blob=await response.blob();if(ticket!==serial)return;const url=URL.createObjectURL(blob);urls.push(url);el(id).src=url;el(id).hidden=false;
    }
    async function show(job){
      if(!isOpen())return;
      const wasBusy=busy;
      const ticket=++serial;current=job;busy=['queued','processing'].includes(job.status);controls();clearImages();
      if(previewDialog.open){
        title.textContent=projectName(job);nameEditing(false);
        previewMeta.hidden=false;previewDelete.disabled=busy;
        const date=el('tryon-preview-date');
        date.dateTime=job.created_at;date.textContent=new Date(job.created_at).toLocaleDateString();
        status(job.status==='completed'?'':job.message);
      }else{
        status(job.status==='completed'?'':job.message);
      }
      el('tryon-save').textContent=job.saved?'Saved':'Save privately';
      el('tryon-save').disabled=job.saved||job.status!=='completed';
      await Promise.all([
        displayImage('tryon-before',job.person_url,ticket),
        job.product_url&&displayImage('tryon-garment-result',job.product_url,ticket),
        job.result_url&&displayImage('tryon-after',job.result_url,ticket)
      ]);
      if(ticket!==serial)return;
      if(wasBusy&&!busy)el(job.status==='completed'?'tryon-comparison':'tryon-status').scrollIntoView?.({block:'nearest'});
      if(busy&&isOpen()){clearTimeout(timer);timer=setTimeout(poll,3000);}
    }
    async function poll(){
      if(!current||!isOpen())return;
      try{
        const job=await request('/try-on/jobs/'+current.id);
        if(!isOpen()||!current||job.id!==current.id)return;
        if(job.status!==current.status)await show(job);
        else if(['queued','processing'].includes(job.status))timer=setTimeout(poll,3000);
        if(!['queued','processing'].includes(job.status))await history(false);
      }catch(error){status(error.message+' · Refresh previous projects to check the job.');}
    }
    let historyVersion=0;
    async function history(resume=false){
      const version=++historyVersion;
      const [rows,inputs]=await Promise.all([request('/try-on/jobs'),request('/try-on/inputs')]);
      if(version!==historyVersion||!isOpen())return;
      const parent=el('tryon-history');parent.replaceChildren();parent.textContent='';
      rows.forEach(job=>{
        const row=document.createElement('div'),button=document.createElement('button');
        button.type='button';button.className='tryon-history-preview';
        if(job.result_url){
          const thumbnail=document.createElement('img');thumbnail.src=new URL(job.result_url,api).href;
          thumbnail.alt='Final try-on preview';thumbnail.loading='lazy';button.append(thumbnail);
        }else button.textContent=job.status;
        button.setAttribute('aria-label',`Open ${projectName(job)}`);
        button.onclick=async()=>{
          if(busy&&current?.id!==job.id)return;
          const ticket=++serial;
          clearImages();
          title.textContent=projectName(job);
          nameForm.hidden=editName.hidden=previewMeta.hidden=true;
          title.hidden=false;
          el('tryon-preview-body').append(el('tryon-result'));
          previewDialog.showModal();
          status('Loading preview…');
          try{
            const selected=await request('/try-on/jobs/'+job.id);
            if(ticket===serial&&previewDialog.open)await show(selected);
          }
          catch(error){status(error.message);}
        };
        row.append(button);parent.append(row);
      });
      inputs.filter(input=>!rows.some(job=>job.input_id===input.id)).forEach(input=>{
        const row=document.createElement('div'),text=document.createElement('span'),remove=document.createElement('button');
        text.textContent=`${input.category} · local preparation`;remove.type='button';remove.textContent='Delete preparation and previews';
        remove.onclick=async()=>{if(!confirm('Delete these locally prepared photographs and any associated previews?'))return;try{await request('/try-on/inputs/'+input.id,undefined,'DELETE');await history(false);}catch(error){status(error.message);}};
        row.append(text,remove);parent.append(row);
      });
      if(!rows.length&&!inputs.length)parent.textContent='No generated previews yet.';
      const pending=resume&&rows.find(job=>['queued','processing'].includes(job.status));
      if(pending&&!busy)await show(pending);
    }
    async function open(){
      if(isOpen())return;
      document.querySelectorAll('.screen').forEach(page=>page.classList.remove('active-screen'));
      document.querySelectorAll('#workspace-navigation [data-tab]').forEach(button=>button.removeAttribute('aria-current'));
      entry.setAttribute('aria-current','page');
      screen.classList.add('active-screen');
      el('tryon-workspace').scrollTop=0;
      controls();
      status('Loading private studio…');
      try{
        const [capabilities,garments]=await Promise.all([request('/try-on/capabilities'),request('/local/garments')]);
        projects=garments;const select=el('tryon-project');select.replaceChildren();
        const first=document.createElement('option');first.value='';first.textContent='Use uploaded photo';select.append(first);
        projects.forEach(p=>{const option=document.createElement('option');option.value=p.id;option.textContent=`${p.garment_type} · ${p.size_label||'size unknown'}`;select.append(option);});
        if(!isOpen())return;
        status(capabilities.generation_available?'':'Try-on generation is currently unavailable.');
        await history(true);
      }catch(error){status(error.message);}
    }
    function read(blob){return new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(Error('Could not read image'));reader.readAsDataURL(blob);});}
    function validate(file){if(!file||!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>6_000_000)throw Error('Choose a JPEG, PNG or WebP image up to 6 MB');}
    async function projectPhoto(id){
      const project=projects.find(p=>p.id===id);let imagePath=project?.image_url;
      if(!imagePath)throw Error('Selected garment image is unavailable');
      if(!/^https?:\/\//.test(imagePath)&&!imagePath.startsWith('/local/files/'))imagePath='/local/files/'+imagePath.replace(/^\/+/, '');
      const url=new URL(imagePath,api);
      if(url.origin!==new URL(api).origin||!url.pathname.startsWith('/local/files/'))throw Error('Upload a local garment photograph instead');
      const response=await fetch(url,{credentials:'include',signal:AbortSignal.timeout(30000)});
      if(!response.ok)throw Error('Selected garment image is unavailable');
      const blob=await response.blob();validate(blob);return blob;
    }
    function preview(kind,file=el('tryon-'+kind).files[0],name){
      const input=el('tryon-'+kind),zone=el('tryon-'+kind+'-zone'),image=el('tryon-'+kind+'-upload');
      if(uploadUrls[kind])URL.revokeObjectURL(uploadUrls[kind]);uploadUrls[kind]=null;
      image.hidden=true;zone.classList.remove('has-image');
      if(!file){el('tryon-'+kind+'-name').textContent='JPEG, PNG or WebP · up to 6 MB';return;}
      try{
        validate(file);uploadUrls[kind]=URL.createObjectURL(file);image.src=uploadUrls[kind];image.hidden=false;
        el('tryon-'+kind+'-name').textContent=name||file.name||'Selected image';zone.classList.add('has-image');
      }catch(error){input.value='';el('tryon-'+kind+'-name').textContent=error.message;status(error.message);}
    }
    ['person','product'].forEach(kind=>{
      const input=el('tryon-'+kind),zone=el('tryon-'+kind+'-zone');
      input.addEventListener('change',()=>{if(kind==='product')el('tryon-project').value='';preview(kind);});
      zone.addEventListener('keydown',event=>{if((event.key==='Enter'||event.key===' ')&&!busy){event.preventDefault();input.click();}});
      zone.addEventListener('dragover',event=>{event.preventDefault();if(!busy)zone.classList.add('is-dragover');});
      zone.addEventListener('dragleave',()=>zone.classList.remove('is-dragover'));
      zone.addEventListener('drop',event=>{
        event.preventDefault();zone.classList.remove('is-dragover');if(busy)return;
        try{if(event.dataTransfer.files.length!==1)throw Error('Drop one photograph at a time');validate(event.dataTransfer.files[0]);input.files=event.dataTransfer.files;if(kind==='product')el('tryon-project').value='';preview(kind);}
        catch(error){status(error.message);}
      });
    });
    el('tryon-project').addEventListener('change',async()=>{
      const id=el('tryon-project').value;
      if(!id){preview('product');return;}
      preview('product',null);
      try{const blob=await projectPhoto(id);if(el('tryon-project').value===id)preview('product',blob,'Selected project garment');}
      catch(error){status(error.message);}
    });
    el('tryon-form').addEventListener('submit',async event=>{
      event.preventDefault();if(busy)return;
      busy=true;current=null;++serial;clearTimeout(timer);clearImages();controls();
      try{
        const person=el('tryon-person').files[0];validate(person);
        const projectId=el('tryon-project').value;let product=el('tryon-product').files[0];
        if(projectId)product=await projectPhoto(projectId);
        validate(product);
        if(!isOpen()||!confirm('Do you have permission to use both photos and agree to send them to the FASHN AI Hugging Face Space for processing under its retention policy?')){
          busy=false;controls();return;
        }
        status('Preparing private inputs…');
        el('tryon-waiting').scrollIntoView?.({block:'nearest'});
        const prepared=await request('/try-on/inputs',{person_image:await read(person),product_image:await read(product),category:el('tryon-category').value});
        const job=await request('/try-on/jobs',{input_id:prepared.id,remote_processing_consent:true,photo_type:el('tryon-photo-type').value,project_id:projectId||null});
        if(!isOpen())return;
        await show(job);await history(false);
      }catch(error){busy=false;controls();status(error.message);}
    });
    el('tryon-save').onclick=async()=>{try{await show(await request('/try-on/jobs/'+current.id+'/save',{}));await history(false);}catch(error){status(error.message);}};
    el('tryon-download').onclick=async()=>{try{
      const response=await fetch(api+current.result_url+'?download=true',{credentials:'include'});if(!response.ok)throw Error('Download unavailable');
      const url=URL.createObjectURL(await response.blob()),a=document.createElement('a');a.href=url;a.download='ecostitch-try-on.jpg';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    }catch(error){status(error.message);}};
    el('tryon-refresh').onclick=()=>history(true).catch(error=>status(error.message));
    entry.onclick=open;
    document.addEventListener('eco:tryon-leave',()=>{if(previewDialog.open)previewDialog.close();clearTimeout(timer);waiting(false);++serial;++historyVersion;clearImages();current=null;busy=false;controls();});
  }
  document.addEventListener('eco:authenticated',init);if(window.EcoAuth?.user)init();
})();
