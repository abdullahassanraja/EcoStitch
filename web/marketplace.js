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
    const current=++serial;loading=true;controls();refreshOrderSummary();byId('market-error').textContent='';byId('market-count').textContent='Finding pieces with a second story…';byId('market-grid').replaceChildren();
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
        const meta=node('div',undefined,'market-card-meta');meta.append(node('small',listing.category),node('h2',listing.title),node('strong',money(listing.price_minor)),node('p',listing.available_stock>0?listing.available_stock+' available':'Sold out'),node('p','Made by '+listing.seller.name));open.append(art,meta);open.onclick=()=>showDetail(listing.id);card.append(open);
        if(mine){const row=node('div',undefined,'market-owner-actions');row.append(node('span',listing.moderation_hidden?'Hidden by admin':listing.status,'market-status '+listing.status));if(listing.moderation_hidden)card.append(node('p','Review reason: '+listing.moderation_reason,'market-note'));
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
    if(listing){byId('listing-title').value=listing.title;byId('listing-description').value=listing.description;byId('listing-category').value=listing.category;byId('listing-price').value=(listing.price_minor/100).toFixed(2);byId('listing-stock').value=listing.available_stock;byId('listing-delivery').value=(listing.delivery_fee_minor/100).toFixed(2);listing.photos.forEach(photo=>byId('listing-image-previews').append(image(photo,listing.title)));}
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
    try{const payload={title:byId('listing-title').value.trim(),description:byId('listing-description').value.trim(),category:byId('listing-category').value,price_minor:price,available_stock:Number(byId('listing-stock').value),delivery_fee_minor:Math.round(Number(byId('listing-delivery').value)*100),status,images:await Promise.all(files.map(readFile))};if(snapshot)payload.version=snapshot.version;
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
      info.append(node('p',listing.available_stock>0?listing.available_stock+' available':'Sold out','market-note'));
      info.append(node('p','Delivery: '+money(listing.delivery_fee_minor)+' per order','market-note'));
      if(!listing.is_owner&&listing.status==='published'){
        const buy=node('button',listing.available_stock>0?'Order · Cash on delivery':'Sold out','market-button');buy.type='button';buy.disabled=listing.available_stock<1;buy.onclick=()=>{detail.close();openCheckout(listing);};info.append(buy);
      }
      if(listing.moderation_hidden)info.append(node('p','Hidden by admin: '+listing.moderation_reason+'. You can save edits as a draft; only an admin can restore this listing.','market-note'));
      if(listing.is_owner&&listing.status!=='archived'){const edit=node('button','Edit this listing','market-button');edit.type='button';edit.onclick=()=>{detail.close();openEditor(listing);};info.append(edit);}
      if(!listing.is_owner&&listing.status==='published'){const report=node('button','Report listing','account-text-button');report.type='button';report.onclick=()=>openReport(listing);info.append(report);}
      content.append(gallery,info);
    }catch(error){if(detailRequest===detailSerial)content.replaceChildren(node('p',error.message));}
  }
  byId('listing-detail-close').onclick=()=>detail.close();detail.addEventListener('close',()=>{detailSerial++;});
  const checkout=byId('checkout-dialog'),ordersDialog=byId('orders-dialog'),orderDetail=byId('order-detail-dialog');
  let checkoutListing=null,checkoutKey='',checkoutPayload=null,placing=false,orderView='purchases',orderPage=1,orderSerial=0;
  const statusLabel=value=>({pending:'Awaiting seller confirmation',confirmed:'Confirmed',dispatched:'Dispatched',delivered:'Delivered',cancelled:'Cancelled',rejected:'Declined by seller'}[value]||value);
  const paymentLabel=value=>value==='seller_reported_collected'?'Seller reports COD collected':value==='not_due'?'No payment due':'Cash due on delivery';
  function openCheckout(listing){
    checkoutListing=listing;checkoutKey=crypto.randomUUID();checkoutPayload=null;byId('checkout-form').reset();byId('checkout-error').textContent='';
    byId('checkout-name').value=window.EcoAuth.user.name;byId('checkout-product').textContent=listing.title;byId('checkout-quantity').max=Math.min(99,listing.available_stock);updateTotal();checkout.showModal();
  }
  function updateTotal(){if(!checkoutListing)return;const qty=Number(byId('checkout-quantity').value)||1;byId('checkout-summary').replaceChildren(node('p',qty+' × '+money(checkoutListing.price_minor)),node('p','Delivery: '+money(checkoutListing.delivery_fee_minor)),node('strong','Total due on delivery: '+money(qty*checkoutListing.price_minor+checkoutListing.delivery_fee_minor)));}
  byId('checkout-quantity').oninput=updateTotal;byId('checkout-close').onclick=()=>checkout.close();checkout.addEventListener('cancel',event=>{if(placing)event.preventDefault();});
  byId('checkout-form').addEventListener('input',()=>{if(checkoutPayload&&!placing){checkoutPayload=null;}});
  byId('checkout-form').onsubmit=async event=>{
    event.preventDefault();if(placing||!checkoutListing)return;placing=true;byId('checkout-form').querySelectorAll('input,textarea').forEach(el=>el.disabled=true);byId('checkout-submit').disabled=byId('checkout-close').disabled=true;byId('checkout-error').textContent='';
    if(!checkoutPayload)checkoutPayload={listing_id:checkoutListing.id,listing_version:checkoutListing.version,quantity:Number(byId('checkout-quantity').value),idempotency_key:checkoutKey,delivery:{full_name:byId('checkout-name').value.trim(),phone:byId('checkout-phone').value.trim(),address:byId('checkout-address').value.trim(),city:byId('checkout-city').value.trim(),postal_code:byId('checkout-postal').value.trim(),country:'Pakistan'}};
    try{const order=await request('/orders','POST',checkoutPayload);checkout.close();await showOrder(order.id);await load();}
    catch(error){byId('checkout-error').textContent=error.message;}
    finally{placing=false;byId('checkout-form').querySelectorAll('input,textarea').forEach(el=>el.disabled=false);byId('checkout-submit').disabled=byId('checkout-close').disabled=false;}
  };
  function openOrders(view){orderView=view;orderPage=1;byId('orders-status').value='';loadOrders();ordersDialog.showModal();}
  byId('market-orders-tab').onclick=()=>openOrders('purchases');byId('market-sales-tab').onclick=()=>openOrders('sales');
  byId('orders-refresh').onclick=()=>{refreshOrderSummary();loadOrders();};
  async function refreshOrderSummary(){try{const counts=await request('/order-summary');byId('market-sales-tab').textContent='My sales'+(counts.pending_sales?' · '+counts.pending_sales+' awaiting':'');byId('market-sales-notice').textContent=counts.pending_sales?counts.pending_sales+' order'+(counts.pending_sales===1?'':'s')+' awaiting your confirmation. Open My sales to respond.':'';}catch(_){/* Order views remain available when a summary refresh fails. */}}
  window.addEventListener('focus',()=>{if(screen.classList.contains('active-screen')){refreshOrderSummary();if(ordersDialog.open)loadOrders();}});
  setInterval(()=>{if(!document.hidden&&screen.classList.contains('active-screen'))refreshOrderSummary();},30000);
byId('orders-close').onclick=()=>ordersDialog.close();
  byId('orders-purchases').onclick=()=>{orderView='purchases';orderPage=1;byId('orders-status').value='';loadOrders();};byId('orders-sales').onclick=()=>{orderView='sales';orderPage=1;byId('orders-status').value='';loadOrders();};
  byId('orders-status').onchange=()=>{orderPage=1;loadOrders();};byId('orders-prev').onclick=()=>{if(orderPage>1){orderPage--;loadOrders();}};byId('orders-next').onclick=()=>{orderPage++;loadOrders();};
  async function loadOrders(){
    const current=++orderSerial;byId('orders-heading').textContent=orderView==='sales'?'Orders for your listings':'Your purchases';byId('orders-list').replaceChildren(node('p','Loading your orders…'));byId('orders-error').textContent='';byId('orders-prev').disabled=byId('orders-next').disabled=true;
    byId('orders-purchases').classList.toggle('active',orderView==='purchases');byId('orders-sales').classList.toggle('active',orderView==='sales');
    const params=new URLSearchParams({view:orderView,page:String(orderPage)});if(byId('orders-status').value)params.set('status',byId('orders-status').value);
    try{const result=await request('/orders?'+params);if(current!==orderSerial)return;byId('orders-list').replaceChildren();
      for(const order of result.items){const button=node('button',undefined,'order-list-item');button.type='button';button.append(node('strong',order.product.title),node('span',statusLabel(order.status)),node('small',order.quantity+' item(s) · '+money(order.total_minor)+' · '+(orderView==='sales'?order.buyer.name:order.seller.name)));button.onclick=()=>showOrder(order.id);byId('orders-list').append(button);}
      if(!result.items.length)byId('orders-list').append(node('p','No orders match this view yet.','market-note'));
      byId('orders-page').textContent='Page '+orderPage;byId('orders-prev').disabled=orderPage===1;byId('orders-next').disabled=!result.has_more;
    }catch(error){if(current===orderSerial)byId('orders-error').textContent=error.message;}
  }
  async function showOrder(identifier){
    const content=byId('order-detail-content');content.replaceChildren(node('p','Opening order…'));if(!orderDetail.open)orderDetail.showModal();
    try{const order=await request('/orders/'+identifier);if(!orderDetail.open)return;content.replaceChildren();content.append(node('p','ORDER '+order.id.slice(0,8),'landing-section-label'),node('h2',order.product.title),node('strong',statusLabel(order.status),'order-state'),node('p',paymentLabel(order.payment_status),'market-note'));
      if(order.product.photo_url){const img=image({url:order.product.photo_url},order.product.title);img.className='order-product-photo';content.append(img);}
      content.append(node('p',order.quantity+' × '+money(order.unit_price_minor)+' + delivery '+money(order.delivery_fee_minor)),node('h3','Total: '+money(order.total_minor)),node('p',(order.role==='seller'?'Buyer: '+order.buyer.name:'Seller: '+order.seller.name)));
      const delivery=node('section',undefined,'order-delivery');delivery.append(node('h3','Delivery details'),node('p',order.delivery.full_name),node('p',order.delivery.phone),node('p',order.delivery.address),node('p',order.delivery.city+' '+order.delivery.postal_code+', '+order.delivery.country));content.append(delivery);
      if(order.tracking.carrier||order.tracking.reference)content.append(node('p','Dispatch reference: '+[order.tracking.carrier,order.tracking.reference].filter(Boolean).join(' · '),'market-note'));
      if(order.allowed_actions.length){const form=node('form',undefined,'order-action-form');
        const carrier=node('input');carrier.placeholder='Courier / carrier (optional)';carrier.maxLength=80;carrier.setAttribute('aria-label','Courier or carrier');
        const tracking=node('input');tracking.placeholder='Tracking reference (optional)';tracking.maxLength=100;tracking.setAttribute('aria-label','Tracking reference');
        if(order.allowed_actions.includes('dispatch'))form.append(carrier,tracking);
        const collected=node('input');collected.type='checkbox';if(order.allowed_actions.includes('deliver')){const label=node('label',' I confirm this order was delivered and COD was collected.');label.prepend(collected);form.append(label);}
        const error=node('p',undefined,'order-action-error');error.setAttribute('role','alert');
        const labels={confirm:'Confirm order',reject:'Decline order',cancel:'Cancel order',dispatch:'Mark dispatched',deliver:'Mark delivered & COD collected'};
        for(const action of order.allowed_actions){const button=node('button',labels[action],'market-button '+(['cancel','reject'].includes(action)?'secondary':''));button.type='submit';button.value=action;form.append(button);}
        form.append(error);form.onsubmit=async event=>{event.preventDefault();const action=event.submitter.value;if(action==='deliver'&&!collected.checked){error.textContent='Confirm delivery and cash collection before continuing.';return;}
          const buttons=Array.from(form.querySelectorAll('button'));buttons.forEach(b=>b.disabled=true);
          try{await request('/orders/'+order.id+'/status','POST',{action,version:order.version,carrier:carrier.value,tracking_reference:tracking.value,cod_collected:collected.checked});await showOrder(order.id);if(ordersDialog.open)await loadOrders();await load();}
          catch(e){error.textContent=e.message;}finally{buttons.forEach(b=>b.disabled=false);}
        };content.append(form);
      }
      const history=node('ol',undefined,'order-history');for(const event of order.events)history.append(node('li',statusLabel(event.status)+' · '+event.actor_role+' · '+new Date(event.created_at).toLocaleString()));content.append(node('h3','Order history'),history);
    }catch(error){content.replaceChildren(node('p',error.message));}
  }
  byId('order-detail-close').onclick=()=>orderDetail.close();


  function modal(title){
    const d=node('dialog',undefined,'market-dialog report-dialog'),header=node('header',undefined,'report-dialog-header'),close=node('button','×','report-close'),heading=node('h2',title);
    heading.id='report-heading-'+crypto.randomUUID();d.setAttribute('aria-labelledby',heading.id);close.type='button';close.setAttribute('aria-label','Close reports');close.onclick=()=>d.close();header.append(node('span','MARKETPLACE CARE','report-eyebrow'),close,heading);d.append(header);d.addEventListener('close',()=>d.remove());document.body.append(d);d.showModal();return d;
  }
  function openReport(listing){
    const d=modal('Report a listing'),form=node('form',undefined,'report-form');d.append(node('p','Help us keep this space thoughtful, honest and safe.','report-intro'),node('div',listing.title,'report-product'));
    const reasons=node('fieldset',undefined,'report-reasons');reasons.append(node('legend','What’s the concern?'));let selected='misleading';
    [['misleading','Misleading listing','Photos or description don’t match the product.'],['prohibited','Prohibited content','The item or content should not be offered here.'],['harassment','Harassment','Abusive, offensive or threatening content.'],['other','Something else','Another concern our team should review.']].forEach(([value,title,description],index)=>{
      const label=node('label',undefined,'report-reason'),input=node('input'),text=node('span');input.type='radio';input.name='report-reason';input.value=value;input.checked=index===0;input.onchange=()=>{selected=value;};text.append(node('strong',title),node('small',description));label.append(input,text);reasons.append(label);
    });
    const detailLabel=node('label','Anything else we should know?','report-field'),details=node('textarea'),counter=node('small','Optional · 0 / 1,000','report-counter');details.maxLength=1000;details.rows=4;details.placeholder='Tell us what you noticed…';details.oninput=()=>counter.textContent='Optional · '+details.value.length+' / 1,000';detailLabel.append(details,counter);
    const message=node('p',undefined,'report-error');message.setAttribute('role','alert');const send=node('button','Send report ↗','market-button report-submit');send.type='submit';form.append(reasons,detailLabel,node('p','Your report is shared with our review team. Reporting does not automatically remove a listing.','report-privacy'),message,send);d.append(form);
    form.onsubmit=async e=>{e.preventDefault();send.disabled=true;send.textContent='Sending report…';try{const result=await request('/listings/'+listing.id+'/reports','POST',{reason:selected,details:details.value});const success=node('section',undefined,'report-success');success.setAttribute('role','status');success.append(node('span','✓','report-success-icon'),node('h3','Thanks for looking out.'),node('p',result.message));const done=node('button','Done','market-button report-submit');done.type='button';done.onclick=()=>d.close();success.append(done);form.replaceChildren(success);}catch(error){message.textContent=error.message;send.disabled=false;send.textContent='Send report ↗';}};
  }
  async function openReviewQueue(){
    const d=modal('Listing reports');d.classList.add('report-review-dialog');d.append(node('p','Review concerns, record a decision and keep the community informed.','report-intro'));const filter=node('select'),list=node('div'),message=node('p'),nav=node('div'),prev=node('button','Previous','market-button secondary'),next=node('button','Next','market-button secondary');let reportPage=1;
    filter.className='report-filter';message.className='report-count';nav.className='report-pagination';list.className='report-list';filter.setAttribute('aria-label','Report status');['open','reviewed','dismissed'].forEach(v=>{const o=node('option',v);o.value=v;filter.append(o);});nav.append(prev,next);d.append(filter,message,list,nav);
    async function refresh(){prev.disabled=next.disabled=true;list.replaceChildren();message.textContent='Loading reports…';try{const result=await request('/moderation/reports?status='+filter.value+'&page='+reportPage);message.textContent=result.total+' reports · Page '+reportPage;if(!result.items.length){const empty=node('section',undefined,'report-empty');empty.append(node('span','✓','report-success-icon'),node('h3','All clear here.'),node('p','No '+filter.value+' reports to display.'));list.append(empty);}for(const report of result.items){const card=node('section',undefined,'report-card');card.append(node('span',report.status,'report-badge'),node('h3',report.title_snapshot),node('p',report.reason.replaceAll('_',' '),'report-category'),node('p',report.details||'No additional details provided.','report-description'),node('small',new Date(report.created_at).toLocaleString(),'report-date'));const view=node('button','View listing','account-text-button');view.onclick=()=>openModerationListing(report.listing_id);card.append(view);
      if(report.status==='open'){const f=node('form',undefined,'report-review-form'),label=node('label','Review note','report-field'),note=node('textarea'),decision=node('select'),submit=node('button','Save review','market-button'),error=node('p');note.required=true;note.minLength=3;note.maxLength=1000;label.append(note);decision.setAttribute('aria-label','Review decision');[['reviewed','Reviewed — follow-up needed'],['dismissed','Dismiss report']].forEach(([v,t])=>{const o=node('option',t);o.value=v;decision.append(o);});note.rows=3;note.placeholder='Explain your decision for the review record…';error.className='report-error';error.setAttribute('role','alert');submit.type='submit';const decisionLabel=node('label','Decision','report-field');decisionLabel.append(decision);f.append(label,decisionLabel,error,submit);f.onsubmit=async e=>{e.preventDefault();submit.disabled=true;try{await request('/moderation/reports/'+report.id+'/review','POST',{status:decision.value,note:note.value,version:report.version});await refresh();}catch(ex){error.textContent=ex.message;submit.disabled=false;}};card.append(f);}else card.append(node('p',report.review_note));list.append(card);}prev.disabled=reportPage===1;next.disabled=!result.has_more;}catch(error){message.textContent=error.message;}}
    filter.onchange=()=>{reportPage=1;refresh();};prev.onclick=()=>{reportPage--;refresh();};next.onclick=()=>{reportPage++;refresh();};refresh();
  }

  function moderationCard(listing,refresh){
    const card=node('section',undefined,'report-card');card.append(node('span',listing.moderation_hidden?'Hidden':'Published','report-badge'),node('h3',listing.title),node('p',listing.description,'report-description'),node('p','Seller: '+listing.seller.name));
    for(const photo of listing.photos)card.append(image(photo,listing.title));
    if(listing.moderation_reason)card.append(node('p','Latest moderation reason: '+listing.moderation_reason,'market-note'));
    const history=node('ol',undefined,'order-history');for(const event of listing.moderation_events)history.append(node('li',event.action+' · '+event.note+' · '+new Date(event.created_at).toLocaleString()));card.append(history);
    if(listing.moderation_hidden||listing.status==='published'){
      const form=node('form',undefined,'report-review-form'),label=node('label',listing.moderation_hidden?'Reason for restoring to draft':'Reason for hiding','report-field'),note=node('textarea'),submit=node('button',listing.moderation_hidden?'Restore to seller draft':'Hide listing','market-button'),error=node('p',undefined,'report-error');note.required=true;note.minLength=5;note.maxLength=1000;note.rows=3;label.append(note);submit.type='submit';error.setAttribute('role','alert');form.append(label,node('p',listing.moderation_hidden?'The seller must review and publish it again.':'This removes it from discovery and blocks new orders. Existing orders are preserved.','market-note'),error,submit);
      form.onsubmit=async event=>{event.preventDefault();submit.disabled=true;try{await request('/moderation/listings/'+listing.id+'/visibility','POST',{hidden:!listing.moderation_hidden,note:note.value,version:listing.version});await refresh();await load();}catch(ex){error.textContent=ex.message;submit.disabled=false;}};card.append(form);
    }return card;
  }
  async function openModerationListing(identifier){const d=modal('Review listing'),content=node('div');d.append(content);async function refresh(){content.replaceChildren(node('p','Loading listing…'));try{const listing=await request('/moderation/listings/'+identifier);content.replaceChildren(moderationCard(listing,refresh));}catch(error){content.replaceChildren(node('p',error.message));}}await refresh();}
  async function openListingManagement(){const d=modal('Manage listings');d.classList.add('report-review-dialog');const filter=node('select'),list=node('div'),message=node('p'),previous=node('button','Previous','market-button secondary'),next=node('button','Next','market-button secondary'),nav=node('div',undefined,'report-pagination');let currentPage=1,managementSerial=0;filter.setAttribute('aria-label','Listing visibility');for(const [value,label] of [['false','Published'],['true','Hidden by admin']]){const option=node('option',label);option.value=value;filter.append(option);}nav.append(previous,next);d.append(filter,message,list,nav);
    async function refresh(){const serial=++managementSerial;previous.disabled=next.disabled=true;list.replaceChildren();try{const result=await request('/moderation/listings?hidden='+filter.value+'&page='+currentPage);if(serial!==managementSerial||!d.open)return;message.textContent=result.total+' listings · Page '+currentPage;result.items.forEach(listing=>list.append(moderationCard(listing,refresh)));if(!result.items.length)list.append(node('p','No listings in this view.','market-note'));previous.disabled=currentPage===1;next.disabled=!result.has_more;}catch(error){message.textContent=error.message;}}
    filter.onchange=()=>{currentPage=1;refresh();};previous.onclick=()=>{currentPage--;refresh();};next.onclick=()=>{currentPage++;refresh();};await refresh();
  }
  request('/moderation/access').then(access=>{if(access.is_admin){for(const [label,action] of [['Review reports',openReviewQueue],['Manage listings',openListingManagement]]){const button=node('button',label,'market-button secondary');button.type='button';button.onclick=action;byId('market-orders-tab').parentElement.append(button);}}}).catch(()=>{});
});
