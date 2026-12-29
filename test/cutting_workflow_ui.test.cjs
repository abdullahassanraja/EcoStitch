/* UI state and review gating tests; browser visual checks remain separate. */
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
function fixture(){
  const elements=new Map(),calls=[],revoked=[],maps=[];let saved=null,confirmed=false,fail=false;
  class Element{
    constructor(){this.events={};this.children=[];this.value='';this.style={};this.textContent='';this.hidden=false;this.checked=false;}
    addEventListener(name,fn){this.events[name]=fn;}
    async fire(name){return this.events[name]?.();}
    replaceChildren(){this.children=[];this.value='';}
    append(n){this.children.push(n);if(this.children.length===1)this.value=n.value;}
    removeAttribute(key){delete this[key];}
    click(){}
  }
  const el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
  const preview=()=>({id:'review-1',product_id:'small_pouch',assets:{overlay_url:'/overlay',patch_sheet_url:'/patches',mockup_url:'/mockup'},
    layout:[{id:'V1.C1:1',name:'Body',placements:[]}],scale_note:'Approximate size estimate',note:'Illustrative product preview',available_stocks:[{id:'V1.C1:1',name:'Body'}],
    patches:[{piece_id:'1:1',name:'Pouch body',stock_id:'V1.C1:1',x_cm:0,y_cm:0,rotated:false}]});
  const request=async(url,body)=>{
    calls.push({url,body});if(fail&&body)throw Error('Target panels overlap');
    if(url.endsWith('/confirm')){confirmed=true;return {preview:saved,confirmed};}
    if(body){saved=preview();confirmed=false;}
    return {preview:saved,confirmed};
  };
  let serial=0;
  class AssetURL extends URL{static createObjectURL(){return 'blob:cut-'+(++serial);}static revokeObjectURL(url){revoked.push(url);}}
  const window={ECOSTITCH_API_BASE:'http://127.0.0.1:8001',EcoSegmentation:{request},EcoPanelMap:{draw:value=>maps.push(value)}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../web/cutting-review.js'),'utf8'),{
    window,document:{getElementById:el,createElement:()=>new Element()},URL:AssetURL,
    fetch:async()=>({ok:true,blob:async()=>new Blob(['image'])}),setTimeout:()=>0});
  return {window,el,calls,revoked,maps,setFail:value=>fail=value};
}
test('no export until current cutting preview is explicitly reviewed',async()=>{
  const f=fixture();await f.window.EcoCutting.open('garment',{id:'small_pouch'});
  assert.equal(f.el('cutting-pdf').disabled,true);assert.match(f.el('cutting-status').textContent,/Generate/);
  assert.equal(f.el('stitching-download-pdf').disabled,true);
  await f.el('cutting-generate').fire('click');
  assert.equal(f.maps[0].layout[0].id,'V1.C1:1');assert.equal(f.el('cutting-mockup').hidden,false);
  assert.equal(f.el('cutting-pdf').disabled,true);
  assert.equal(f.el('cutting-confirm').textContent,'Continue');
  await f.el('cutting-confirm').fire('click');assert.equal(f.el('cutting-pdf').disabled,false);
  assert.equal(f.el('stitching-download-pdf').disabled,false);
  assert.deepEqual(JSON.parse(JSON.stringify(f.calls.at(-1).body)),{preview_id:'review-1',review_acknowledged:true});
});
test('invalid manual adjustment preserves saved images and supports a retry',async()=>{
  const f=fixture();await f.window.EcoCutting.open('g',{id:'small_pouch'});await f.el('cutting-generate').fire('click');
  const before=f.el('cutting-patches').src;f.setFail(true);f.el('cutting-x').value='4';await f.el('cutting-apply').fire('click');
  assert.match(f.el('cutting-status').textContent,/overlap.*last valid/s);assert.equal(f.el('cutting-patches').src,before);
  assert.equal(f.calls.at(-1).body.expected_preview_id,'review-1');assert.equal(f.el('cutting-apply').disabled,false);
});
test('switching products clears old assets and review permission',async()=>{
  const f=fixture();await f.window.EcoCutting.open('g',{id:'small_pouch'});await f.el('cutting-generate').fire('click');
  await f.el('cutting-confirm').fire('click');await f.window.EcoCutting.open('g2',{id:'coaster'});
  assert.equal(f.revoked.length,2);assert.equal(f.el('cutting-pdf').disabled,true);
  // The mock returns an old record; the UI also rejects a mismatched selection.
  assert.equal(f.calls.at(-1).url,'/garments/g2/cutting-review');
});
