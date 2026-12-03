/* Authenticated listings; drafts never appear in another user's catalogue. */
document.addEventListener('eco:authenticated',()=>{
  const byId=id=>document.getElementById(id),api=window.EcoAuth.api;
  const screen=byId('marketplace-screen'),editor=byId('listing-editor'),detail=byId('listing-detail');
  let mine=false,page=1,seller=null,editing=null,files=[],previewUrls=[],loading=false,serial=0,detailSerial=0,saving=false;
  const money=value=>new Intl.NumberFormat('en-PK',{style:'currency',currency:'PKR',minimumFractionDigits:2,maximumFractionDigits:2}).format(value/100);
  const node=(tag,text,className)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(className)el.className=className;return el;};
  async function request(path,method='GET',body){
    const response=await fetch(api+'/marketplace'+path,{method,headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(30000)});
    if(!response.ok){const data=await response.json();throw new Error(typeof data.detail==='string'?data.detail:'Check your listing fields and try again.');}
    return response.json();
  }
  function image(photo,alt){const img=document.createElement('img');img.src=api+photo.url;img.alt=alt;img.loading='lazy';return img;}
  function controls(){byId('market-browse-tab').classList.toggle('active',!mine);byId('market-mine-tab').classList.toggle('active',mine);byId('market-status-filter').hidden=!mine;byId('market-seller-filter').hidden=!seller;}
  async function load(){
    const current=++serial;loading=true;controls();byId('market-error').textContent='';byId('market-count').textContent='Finding pieces with a second story…';byId('market-grid').replaceChildren();
    byId('market-prev').disabled=byId('market-next').disabled=true;
    const query=new URLSearchParams({query:byId('market-query').value.trim(),sort:byId('market-sort').value,page:String(page),mine:String(mine)});
    if(byId('market-category').value)query.set('category',byId('market-category').value);
    if(mine&&byId('market-status').value)query.set('status',byId('market-status').value);
    if(seller)query.set('seller',seller.id);
    try{
      const result=await request('/listings?'+query);if(current!==serial)return;
      byId('market-count').textContent=`${result.total} ${mine?'listing':'piece'}${result.total===1?'':'s'} ${mine?'in your collection':'to discover'}`;
      byId('market-page').textContent='Page '+page;byId('market-prev').disabled=page===1;byId('market-next').disabled=!result.has_more;
      for(const listing of result.items){
        const card=node('article',undefined,'market-card'),open=node('button',undefined,'market-card-open');open.type='button';open.setAttribute('aria-label','View '+listing.title);
        const art=node('div',undefined,'market-card-image');if(listing.photos.length)art.append(image(listing.photos[0],listing.title));else art.append(node('span','✳','market-no-photo'));
        const meta=node('div',undefined,'market-card-meta');meta.append(node('small',listing.category),node('h2',listing.title),node('strong',money(listing.price_minor)),node('p','Made by '+listing.seller.name));open.append(art,meta);open.onclick=()=>showDetail(listing.id);card.append(open);
        if(mine){const row=node('div',undefined,'market-owner-actions');row.append(node('span',listing.status,'market-status '+listing.status));
          const edit=node('button','Edit','account-text-button');edit.type='button';edit.disabled=listing.status==='archived';edit.onclick=()=>openEditor(listing);row.append(edit);
          const state=node('button',listing.status==='archived'?'Restore draft':'Archive','account-text-button');state.type='button';state.onclick=async()=>{state.disabled=true;try{await request('/listings/'+listing.id+'/status','POST',{status:listing.status==='archived'?'draft':'archived',version:listing.version});await load();}catch(error){byId('market-error').textContent=error.message;}finally{state.disabled=false;}};row.append(state);card.append(row);
        }byId('market-grid').append(card);
      }
      if(!result.items.length){const empty=node('div',undefined,'market-empty');empty.append(node('span','✳'),node('h2',mine?'Your next chapter starts here.':'Good things are on their way.'),node('p',mine?'Create your first listing. Save a draft until you’re ready to share it.':'No pieces match these filters yet. Try another search or share something you’ve made.'));byId('market-grid').append(empty);}
    }catch(error){if(current===serial){byId('market-error').textContent=error.message;byId('market-count').textContent='Could not load listings.';}}
    finally{if(current===serial)loading=false;}
  }
  function show(){document.dispatchEvent(new Event('eco:marketplace-open'));document.querySelectorAll('.screen').forEach(s=>s.classList.remove('active-screen'));screen.classList.add('active-screen');screen.querySelector('.screen-content').scrollTop=0;page=1;load();}
  byId('btn-open-marketplace').onclick=show;document.querySelector('[data-tab="gallery"]').addEventListener('click',show);
  byId('market-back').onclick=()=>{++serial;screen.classList.remove('active-screen');document.querySelectorAll('.nav-item').forEach(el=>el.classList.toggle('active',el.dataset.tab==='home'));document.dispatchEvent(new Event('eco:marketplace-close'));};
  byId('market-browse-tab').onclick=()=>{mine=false;seller=null;page=1;load();};byId('market-mine-tab').onclick=()=>{mine=true;seller=null;page=1;load();};
  byId('market-search-form').onsubmit=event=>{event.preventDefault();page=1;load();};
  for(const name of ['market-category','market-sort','market-status'])byId(name).onchange=()=>{page=1;load();};
  byId('market-prev').onclick=()=>{if(!loading&&page>1){page--;load();}};byId('market-next').onclick=()=>{if(!loading){page++;load();}};
  byId('market-clear-seller').onclick=()=>{seller=null;page=1;load();};
  function clearPreviews(){previewUrls.forEach(URL.revokeObjectURL);previewUrls=[];byId('listing-image-previews').replaceChildren();}
  function openEditor(listing){
    if(saving)return;
    editing=listing||null;files=[];byId('listing-form').reset();byId('listing-form-error').textContent='';clearPreviews();
    byId('listing-editor-title').textContent=listing?'Edit your listing':'Create a listing';
    if(listing){byId('listing-title').value=listing.title;byId('listing-description').value=listing.description;byId('listing-category').value=listing.category;byId('listing-price').value=(listing.price_minor/100).toFixed(2);listing.photos.forEach(photo=>byId('listing-image-previews').append(image(photo,listing.title)));}
    if(!editor.open)editor.showModal();
  }
  byId('market-create').onclick=()=>openEditor();byId('listing-editor-close').onclick=()=>editor.close();editor.addEventListener('close',clearPreviews);editor.addEventListener('cancel',event=>{if(saving)event.preventDefault();});
  byId('listing-images').onchange=()=>{
    files=Array.from(byId('listing-images').files);byId('listing-form-error').textContent='';
    if(files.length>4||files.some(f=>f.size>6000000||!['image/jpeg','image/png','image/webp'].includes(f.type))){files=[];byId('listing-images').value='';byId('listing-form-error').textContent='Choose up to 4 JPEG, PNG or WebP photos, at most 6 MB each.';return;}
    clearPreviews();files.forEach(file=>{const url=URL.createObjectURL(file);previewUrls.push(url);const img=document.createElement('img');img.src=url;img.alt=file.name;byId('listing-image-previews').append(img);});
  };
  const readFile=file=>new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(new Error('Could not read this photo. Please select it again.'));reader.readAsDataURL(file);});
  byId('listing-form').onsubmit=async event=>{
    event.preventDefault();if(saving)return;byId('listing-form-error').textContent='';
    const text=byId('listing-price').value;if(!/^\d+(\.\d{1,2})?$/.test(text)){byId('listing-form-error').textContent='Use a price with at most 2 decimal places.';return;}
    const [whole,fraction='']=text.split('.'),price=Number(whole)*100+Number(fraction.padEnd(2,'0'));
    const status=event.submitter?.value||'draft';if(status==='published'&&!files.length&&!editing?.photos.length){byId('listing-form-error').textContent='Add at least one photo before publishing.';return;}
    saving=true;const snapshot=editing;
    byId('listing-editor-close').disabled=true;byId('listing-save-draft').disabled=byId('listing-publish').disabled=true;
    try{const payload={title:byId('listing-title').value.trim(),description:byId('listing-description').value.trim(),category:byId('listing-category').value,price_minor:price,status,images:await Promise.all(files.map(readFile))};if(snapshot)payload.version=snapshot.version;
      await request('/listings'+(snapshot?'/'+snapshot.id:''),snapshot?'PUT':'POST',payload);editor.close();mine=true;seller=null;byId('market-status').value='';page=1;await load();
    }catch(error){byId('listing-form-error').textContent=error.message;}finally{saving=false;byId('listing-editor-close').disabled=false;byId('listing-save-draft').disabled=byId('listing-publish').disabled=false;}
  };
  async function showDetail(identifier){
    const detailRequest=++detailSerial;const content=byId('listing-detail-content');content.replaceChildren(node('p','Opening this piece…'));if(!detail.open)detail.showModal();
    try{const listing=await request('/listings/'+identifier);if(!detail.open||detailRequest!==detailSerial)return;content.replaceChildren();
      const gallery=node('div',undefined,'market-detail-gallery');listing.photos.forEach(photo=>gallery.append(image(photo,listing.title)));if(!listing.photos.length)gallery.append(node('span','✳','market-no-photo'));
      const info=node('div',undefined,'market-detail-info');info.append(node('small',listing.category),node('h2',listing.title),node('strong',money(listing.price_minor),'market-detail-price'),node('p',listing.description,'market-description'));
      const sellerButton=node('button','Made by '+listing.seller.name+' ↗','market-seller-button');sellerButton.type='button';sellerButton.onclick=async()=>{try{const profile=await request('/sellers/'+listing.seller.id);seller=profile;mine=false;page=1;byId('market-seller-label').textContent=profile.name+' · '+profile.published_listings+' published piece'+(profile.published_listings===1?'':'s');detail.close();await load();}catch(error){info.append(node('p',error.message));}};
      if(listing.status==='published')info.append(sellerButton);else info.append(node('p','Private '+listing.status+' · only you can view this listing.','market-note'));
      info.append(node('p','Ordering will be available soon.','market-note'));
      if(listing.is_owner&&listing.status!=='archived'){const edit=node('button','Edit this listing','market-button');edit.type='button';edit.onclick=()=>{detail.close();openEditor(listing);};info.append(edit);}
      content.append(gallery,info);
    }catch(error){if(detailRequest===detailSerial)content.replaceChildren(node('p',error.message));}
  }
  byId('listing-detail-close').onclick=()=>detail.close();detail.addEventListener('close',()=>{detailSerial++;});
});
