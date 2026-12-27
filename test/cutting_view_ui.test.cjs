/* Exercise the actual canvas fitting code without changing garment geometry. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../web/panel-review.js'),'utf8');
const fit=source.match(/  function fitPreview\(\) \{[\s\S]*?\n  \}/)[0];

function display(width,height,available,viewportHeight){
  const view={width,height,parentElement:{clientWidth:available},style:{}};
  vm.runInNewContext(fit+'\nfitPreview();',{view,window:{innerHeight:viewportHeight}});
  return view;
}

test('all five category layouts keep one physical scale on desktop and phone',()=>{
  const layouts={short_sleeve_top:[1200,580],long_sleeve_top:[1200,776],
    trousers:[1200,776],sleeved_dress:[1200,720],sleeveless_dress:[1200,350]};
  for(const [category,[width,height]] of Object.entries(layouts)){
    for(const [available,viewport] of [[560,720],[320,640],[760,400]]){
      const view=display(width,height,available,viewport);
      const w=parseFloat(view.style.width),h=parseFloat(view.style.height);
      assert.ok(Math.abs(w/h-width/height)<1e-10,category+' must not stretch');
      assert.ok(w<=available+1e-8);assert.ok(h<=Math.min(400,viewport*.48)+1e-8);
      assert.equal(view.width,width);assert.equal(view.height,height);
    }
  }
});

test('portrait/landscape editor and hidden tabs preserve intrinsic coordinates',()=>{
  for(const [width,height] of [[800,1600],[1600,800]]){
    const view=display(width,height,320,640);
    assert.ok(Math.abs(parseFloat(view.style.width)/parseFloat(view.style.height)-width/height)<1e-10);
  }
  assert.deepEqual(display(1200,776,0,720).style,{});
});
