const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
function fixture(jobState='queued'){
  const elements=new Map(),calls=[],events={},intervals=[];let urlId=0,projects=[],previous=[],cleared=0,consent=false;
  class Element{
    constructor(){this.events={};this.children=[];this.checked=false;this.files=[];this.value='';this.hidden=true;this.open=false;const names=new Set();this.classList={add:n=>names.add(n),remove:n=>names.delete(n),contains:n=>names.has(n)};}
    addEventListener(name,fn){this.events[name]=fn;}
    append(...items){this.children.push(...items);}prepend(item){this.children.unshift(item);}
    replaceChildren(){this.children=[];}removeAttribute(key){delete this[key];}
    setAttribute(key,value){this[key]=value;}
    querySelectorAll(){return [...elements.entries()].filter(([id])=>['tryon-person','tryon-product','tryon-consent','tryon-category','tryon-project','tryon-photo-type','tryon-generate'].includes(id)).map(([,e])=>e);}
    showModal(){this.open=true;}close(){this.open=false;this.events.close?.();}click(){this.clicked=true;}
  }
  const el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
  const job={id:'job',input_id:'input',category:'tops',status:jobState,message:jobState==='failed'?'GPU quota exhausted':'Hosted status',created_at:'2026-12-28T00:00:00Z',person_url:'/before',product_url:'/garment',result_url:jobState==='completed'?'/after':null};
  class Reader{readAsDataURL(){this.result='data:image/jpeg;base64,abc';this.onload();}}
  class LocalURL extends URL{static createObjectURL(){return 'blob:'+ ++urlId;}static revokeObjectURL(){}}
  const fetch=async(url,options={})=>{
    calls.push({url:String(url),...options});let data={};
    if(String(url).endsWith('/capabilities'))data={generation_available:true,message:'Consent required'};
    else if(String(url).endsWith('/local/garments'))data=projects;
    else if(String(url).endsWith('/jobs'))data=options.method==='POST'?job:previous;
    else if(String(url).endsWith('/inputs'))data=options.method==='POST'?{id:'input'}:[];
    else if(String(url).endsWith('/jobs/job'))data=job;
    else if(String(url).endsWith('/save'))data={...job,saved:true};
    return {ok:true,json:async()=>data,blob:async()=>new Blob(['image'],{type:'image/jpeg'})};
  };
  const document={getElementById:el,createElement:()=>new Element(),querySelectorAll:()=>[],addEventListener:(n,fn)=>events[n]=fn};
  const window={ECOSTITCH_API_BASE:'http://127.0.0.1:8001',EcoAuth:{user:{id:'a'}}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../web/try-on.js'),'utf8'),{window,document,fetch,URL:LocalURL,FileReader:Reader,AbortSignal,Blob,setTimeout:()=>1,clearTimeout:()=>{},setInterval:fn=>{intervals.push(fn);return intervals.length;},clearInterval:()=>cleared++,confirm:()=>consent});
  el('tryon-category').value='tops';el('tryon-photo-type').value='flat-lay';
  el('tryon-person').files=el('tryon-product').files=[{type:'image/jpeg',size:100}];
  return {el,calls,intervals,cleared:()=>cleared,allow:()=>consent=true,previous:()=>previous=[job],leave:()=>{el('tryon-screen').classList.remove('active-screen');events['eco:tryon-leave']();},setProjects:value=>projects=value,open:()=>el('btn-open-tryon').onclick(),submit:()=>el('tryon-form').events.submit({preventDefault(){}})};
}
test('opening studio does not generate or transmit photographs; explicit consent required',async()=>{
  const f=fixture();await f.open();assert.equal(f.calls.filter(c=>c.method==='POST').length,0);
  await f.submit();assert.equal(f.calls.filter(c=>c.method==='POST').length,0);
  f.allow();await f.submit();
  const posts=f.calls.filter(c=>c.method==='POST');assert.equal(posts.length,2);
  assert.equal(JSON.parse(posts[1].body).remote_processing_consent,true);
  assert.equal(f.el('tryon-after').hidden,true);assert.equal(f.el('tryon-save').disabled,true);
  assert.equal(f.el('tryon-status').textContent,'Hosted status');
});
test('completed preview enables private save/download',async()=>{
  const f=fixture('completed');await f.open();f.allow();await f.submit();
  assert.equal(f.el('tryon-after').hidden,false);assert.equal(f.el('tryon-download').disabled,false);
  await f.el('tryon-save').onclick();assert.equal(f.el('tryon-save').textContent,'Saved');
});
test('quota failure never displays an output; bad images never submit',async()=>{
  const f=fixture('failed');await f.open();f.allow();await f.submit();
  assert.equal(f.el('tryon-after').hidden,true);assert.equal(f.el('tryon-download').disabled,true);assert.match(f.el('tryon-status').textContent,/quota/);
  const g=fixture();await g.open();g.el('tryon-person').files=[{type:'text/html',size:100}];g.allow();await g.submit();
  assert.equal(g.calls.filter(c=>c.method==='POST').length,0);
});
test('owned project selection resolves raw storage paths through authenticated files API',async()=>{
  const f=fixture();f.setProjects([{id:'g',garment_type:'t_shirt',size_label:'M',image_url:'originals/g.png'}]);
  await f.open();f.el('tryon-project').value='g';f.allow();await f.submit();
  assert.ok(f.calls.some(c=>c.url==='http://127.0.0.1:8001/local/files/originals/g.png'));
  const request=f.calls.find(c=>c.url.endsWith('/jobs')&&c.method==='POST');assert.equal(JSON.parse(request.body).project_id,'g');
});
test('the sidebar opens the studio directly without inference',async()=>{
  const f=fixture();
  const opening=f.open();
  assert.equal(f.el('tryon-screen').classList.contains('active-screen'),true);
  await opening;
  assert.ok(f.calls.some(c=>c.url.endsWith('/try-on/capabilities')));
  assert.equal(f.calls.filter(c=>c.method==='POST').length,0);
});
test('drag/drop previews locally and rejects invalid files',async()=>{
  const f=fixture();await f.open();f.allow();
  const file={type:'image/jpeg',size:100,name:'garment.jpg'};
  f.el('tryon-product-zone').events.drop({preventDefault(){},dataTransfer:{files:[file]}});
  assert.equal(f.el('tryon-product-upload').hidden,false);assert.equal(f.el('tryon-product-name').textContent,'garment.jpg');
  f.allow();f.el('tryon-product-zone').events.drop({preventDefault(){},dataTransfer:{files:[{type:'text/html',size:100}]}});
  assert.equal(f.calls.filter(c=>c.method==='POST').length,0);
  f.el('tryon-person-zone').events.keydown({key:'Enter',preventDefault(){}});assert.equal(f.el('tryon-person').clicked,true);
});
test('waiting tips rotate independently of genuine status and stop when closed',async()=>{
  const f=fixture();await f.open();f.allow();await f.submit();
  assert.match(f.el('tryon-generate').textContent,/Doing magic/);assert.equal(f.el('tryon-waiting').hidden,false);
  const status=f.el('tryon-status').textContent,tip=f.el('tryon-wait-tip').textContent;f.intervals[0]();
  assert.notEqual(f.el('tryon-wait-tip').textContent,tip);assert.equal(f.el('tryon-status').textContent,status);assert.doesNotMatch(f.el('tryon-wait-tip').textContent,/%/);
  f.leave();assert.equal(f.el('tryon-waiting').hidden,true);assert.ok(f.cleared()>0);
});
test('selecting an owned garment previews it locally before any consented generation',async()=>{
  const f=fixture();f.setProjects([{id:'g',garment_type:'t_shirt',image_url:'originals/g.png'}]);await f.open();
  f.el('tryon-project').value='g';f.allow();await f.el('tryon-project').events.change();
  assert.equal(f.el('tryon-product-upload').hidden,false);assert.equal(f.el('tryon-product-name').textContent,'Selected project garment');
  assert.equal(f.calls.filter(c=>c.method==='POST').length,0);
});

test('history thumbnails show only results and opening a project loads all three photos',async()=>{
  const f=fixture('completed');
  f.previous();await f.open();
  const card=f.el('tryon-history').children[0].children[0];
  assert.equal(card.children.filter(node=>node.src).length,1);
  assert.equal(card.children.length,1);
  assert.equal(f.el('tryon-history').children[0].children.length,1);
  assert.equal(card.children[0].src,'http://127.0.0.1:8001/after');
  assert.equal(f.calls.some(call=>call.url.endsWith('/before')||call.url.endsWith('/garment')),false);
  await card.onclick();
  assert.equal(f.el('tryon-project-preview').open,true);
  assert.equal(f.el('tryon-preview-status').textContent,'');
  assert.equal(f.el('tryon-preview-meta').hidden,false);
  for(const id of ['tryon-before','tryon-garment-result','tryon-after'])assert.equal(f.el(id).hidden,false);
  assert.equal(f.calls.filter(call=>call.method==='POST').length,0);
  f.el('tryon-preview-close').onclick();
  assert.equal(f.el('tryon-project-preview').open,false);
});
