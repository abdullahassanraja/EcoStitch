const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
function fixture(){
  const elements=new Map(),calls=[];let response={guide:null,setup:'Local setup'};
  class Element{
    constructor(){this.hidden=false;this.textContent='';this.children=[];this.events={};}
    addEventListener(name,fn){this.events[name]=fn;}
    replaceChildren(){this.children=[];}
    append(...items){this.children.push(...items);}
  }
  const el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
  const window={EcoSegmentation:{request:async(url,body)=>{calls.push({url,body});return response;}}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../web/stitching-guide.js'),'utf8'),{window,document:{getElementById:el,createElement:()=>new Element()}});
  return {window,el,calls,respond:value=>response=value};
}
const settle=()=>new Promise(resolve=>setImmediate(resolve));
test('cutting confirmation gates guide and navigation never generates',async()=>{
  const f=fixture();await f.window.EcoStitching.setProject('g',false,'cut');
  assert.equal(f.el('stitching-section').hidden,true);assert.equal(f.calls.length,0);
  await f.window.EcoStitching.setProject('g',true,'cut');
  assert.equal(f.calls.length,1);assert.equal(f.calls[0].body,undefined);
  await f.window.EcoStitching.setProject('g',true,'cut');assert.equal(f.calls.length,1);
  f.el('stitching-personalize').events.click();await settle();
  assert.equal(f.calls[1].body.personalize,true);
  await f.window.EcoStitching.setProject('g',false,'new-cut');assert.equal(f.el('stitching-section').hidden,true);
});
test('stored button and safe text render exact locked dimensions',async()=>{
  const f=fixture();await f.window.EcoStitching.setProject('g',true,'cut');
  f.respond({guide:{method:'stored',guide:{title:'Pouch',materials:['Thread'],tools:['Scissors'],preparation:['Check'],fabric_tips:['Care'],limitations:['Estimated'],locked_project:{panels:[{id:'P1',name:'<img onerror=bad>',quantity:2,cut_width_cm:14,cut_height_cm:11,seam_allowance_cm:1}]},steps:[{title:'Join',panels:['P1'],instruction:'Use listed allowance'}]}}});
  f.el('stitching-stored').events.click();await settle();
  assert.equal(f.calls[1].body.personalize,false);assert.match(f.el('stitching-panels').children[0].textContent,/14 × 11 cm/);
  assert.match(f.el('stitching-panels').children[0].textContent,/<img onerror=bad>/);
  assert.equal(f.el('stitching-steps').children.length,1);
});
