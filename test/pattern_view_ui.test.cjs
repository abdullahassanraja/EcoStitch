/* DOM-event unit tests only; these do not substitute for browser visual checks. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');

function fixture(fail=false){
  const elements=new Map(),requests=[],revoked=[];
  const document={activeElement:null};
  class Element{
    constructor(tag='div'){this.tag=tag;this.attrs={};this.children=[];this.events={};this.style={};this.hidden=false;this.textContent='';this.classes=new Set();this.classList={contains:s=>this.classes.has(s),toggle:(s,on)=>on?this.classes.add(s):this.classes.delete(s)};}
    setAttribute(k,v){this.attrs[k]=String(v);}
    get dataset(){return Object.fromEntries(Object.entries(this.attrs).filter(([k])=>k.startsWith('data-')).map(([k,v])=>[k.slice(5),v]));}
    append(...nodes){this.children.push(...nodes);}
    replaceChildren(...nodes){this.children=[...nodes];}
    addEventListener(name,fn){(this.events[name]??=[]).push(fn);}
    fire(name,data={}){for(const fn of this.events[name]||[])fn({currentTarget:this,preventDefault(){},...data});}
    focus(){document.activeElement=this;this.fire('focus');}
    blur(){document.activeElement=null;this.fire('blur');}
    getBoundingClientRect(){return {left:0,top:0,width:500,height:300};}
    get offsetWidth(){return 240;}
    get offsetHeight(){return 110;}
    querySelectorAll(selector){
      const all=this.children.flatMap(n=>[n,...n.querySelectorAll('*')]);
      if(selector==='*')return all;
      if(selector==='[data-pattern]')return all.filter(n=>n.attrs['data-pattern']);
      if(selector==='polygon[tabindex]')return all.filter(n=>n.tag==='polygon'&&n.attrs.tabindex!==undefined);
      return [];
    }
    querySelector(selector){const id=selector.match(/data-pattern="([^"]+)"/)?.[1];return this.querySelectorAll('[data-pattern]').find(n=>n.attrs['data-pattern']===id)?.children.find(n=>n.tag==='polygon');}
  }
  document.getElementById=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
  document.createElementNS=(_,tag)=>new Element(tag);document.createElement=tag=>new Element(tag);
  const panel=(id,name,x)=>({id,name,dimensions_cm:{width:20,height:30},area_cm2:500,measurement_mode:'manual',
    width_source:'confirmed_upper_width',height_source:'standard_size_fallback',layout_cm:{x,y:14,width:20,height:30},outline:[[0,0],[1,0],[1,1],[0,1]],image_url:'/local/files/'+id+'.png'});
  const data={panels:[panel('A1','Body',5),panel('B1','Sleeve A',35)],view_box_cm:{width:60,height:64},notice:'Illustrative only',texture:{available:true}};
  let serial=0;
  class AssetURL extends URL{static createObjectURL(){return 'blob:test-'+(++serial);}static revokeObjectURL(url){revoked.push(url);}}
  const window={ECOSTITCH_API_BASE:'http://127.0.0.1:8001',EcoSegmentation:{request:async url=>{requests.push(url);if(fail)throw Error('Unavailable');return structuredClone(data);}}};
  const context={window,document,URL:AssetURL,structuredClone,fetch:async()=>{throw Error('Plain patterns must not fetch texture assets');}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../web/pattern-view.js'),'utf8'),context);
  return {window,document,elements,requests,revoked};
}

test('hover reveals ID, name, dimensions, illustrative area and per-dimension fallback',async()=>{
  const f=fixture();await f.window.EcoPatternView.open('owned-project');
  const svg=f.elements.get('pattern-preview'),hit=svg.querySelectorAll('polygon[tabindex]')[0];
  hit.fire('pointerenter',{clientX:490,clientY:290});const tooltip=f.elements.get('pattern-tooltip');
  assert.equal(tooltip.hidden,true);assert.match(f.elements.get('pattern-selection').textContent,/A1 · Body/);assert.match(f.elements.get('pattern-selection').textContent,/20.0 × 30.0 cm/);
  assert.match(f.elements.get('pattern-selection').textContent,/500 cm² template area/);assert.match(f.elements.get('pattern-selection').textContent,/Length: size template/);
  assert.match(f.elements.get('pattern-selection').textContent,/not cutting stock/);assert.equal(hit.events.pointermove,undefined);assert.equal(hit.children.some(n=>n.tag==='title'),false);
  hit.fire('pointerleave');assert.equal(tooltip.hidden,true);
  assert.deepEqual(f.requests,['/garments/owned-project/panels/patterns']);
});

test('tap, focus, arrow keys and Escape expose the same panel details',async()=>{
  const f=fixture();await f.window.EcoPatternView.open('p');const hits=f.elements.get('pattern-preview').querySelectorAll('polygon[tabindex]');
  hits[0].focus();assert.match(f.elements.get('pattern-selection').textContent,/A1/);
  assert.equal(f.elements.get('pattern-piece-list').children[0].attrs['aria-pressed'],'true');
  hits[0].fire('keydown',{key:'ArrowRight'});assert.equal(f.document.activeElement,hits[1]);assert.match(f.elements.get('pattern-selection').textContent,/B1 · Sleeve A/);
  hits[1].fire('click',{clientX:30,clientY:30});assert.equal(f.elements.get('pattern-tooltip').hidden,true);
  hits[1].fire('keydown',{key:'Escape'});assert.equal(f.elements.get('pattern-tooltip').hidden,true);
});

test('unit conversion changes displayed lengths while retaining cm² template area',async()=>{
  const f=fixture();await f.window.EcoPatternView.open('p');f.elements.get('unit-in-btn').classes.add('active');f.elements.get('unit-in-btn').fire('click');
  const hit=f.elements.get('pattern-preview').querySelectorAll('polygon[tabindex]')[0];hit.fire('click',{clientX:10,clientY:10});
  assert.match(f.elements.get('pattern-selection').textContent,/7.9 × 11.8 in/);assert.match(f.elements.get('pattern-selection').textContent,/500 cm²/);
});

test('fit-sheet and zoom controls change only the presentation scale',async()=>{
  const f=fixture();await f.window.EcoPatternView.open('p');const svg=f.elements.get('pattern-preview');
  assert.equal(svg.style.width,'100%');f.elements.get('pattern-zoom-in').fire('click');assert.equal(svg.style.width,'125%');
  f.elements.get('pattern-fit').fire('click');assert.equal(svg.style.width,'100%');assert.equal(svg.attrs['data-fit'],'true');
  assert.deepEqual(f.requests,['/garments/p/panels/patterns']);
});

test('illustration failure leaves an explicit available-fabric fallback; plain reload needs no texture assets',async()=>{
  const failed=fixture(true);await failed.window.EcoPatternView.open('p');assert.match(failed.elements.get('pattern-selection').textContent,/Available fabric review remains available/);
  const f=fixture();await f.window.EcoPatternView.open('p');await f.window.EcoPatternView.open('p');assert.equal(f.revoked.length,0);assert.equal(f.elements.get('pattern-preview').querySelectorAll('*').some(n=>n.tag==='image'),false);
});
