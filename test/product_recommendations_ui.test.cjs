/* Actual target renderer with canvas spies; not browser visual acceptance. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const code=fs.readFileSync(path.join(__dirname,'../web/impact.js'),'utf8');
const render=code.match(/  function renderProductPanels\(product\)\{[\s\S]*?\n  function showSelected/)[0].replace(/\n  function showSelected$/,'');
const products=JSON.parse(fs.readFileSync(path.join(__dirname,'../config/product_panels.json'),'utf8')).products;

test('all product sizes render labelled white target patterns at one shared scale',()=>{
  for(const product of products){
    const canvases=[];
    function element(tag){
      const context={rectangles:[],fills:[],setLineDash(){},fillRect(...r){this.fills.push({color:this.fillStyle,r});},strokeRect(...r){this.rectangles.push(r);},fillText(){},save(){},translate(){},rotate(){},restore(){}};
      const node={children:[],attrs:{},append(...n){this.children.push(...n);},replaceChildren(){this.children=[];},setAttribute(k,v){this.attrs[k]=v;},getContext(){return context;}};
      if(tag==='canvas')canvases.push(node);
      return node;
    }
    const grid=element('div');
    vm.runInNewContext(render+'\nrenderProductPanels(product);',{product,byId:()=>grid,document:{createElement:element}});
    assert.equal(grid.children.length,product.pieces.length);
    const scales=[];
    product.pieces.forEach((piece,i)=>{
      const card=grid.children[i],ctx=canvases[i].getContext('2d'),cut=ctx.rectangles[0],seam=ctx.rectangles[1];
      assert.equal(ctx.fills.length,1);assert.equal(ctx.fills[0].color,'#fff');
      assert.equal(card.children[0].textContent,`P${i+1} · ${piece.name} × ${piece.quantity}`);
      assert.match(card.children[2].textContent,/Finished .* · Cut .* cm/);
      assert.ok(Math.abs(cut[2]/cut[3]-piece.width_cm/piece.height_cm)<1e-10);
      const scale=cut[2]/piece.width_cm;scales.push(scale);
      assert.ok(Math.abs((cut[2]-seam[2])/scale-2*piece.seam_allowance_cm)<1e-10);
      assert.ok(cut[2]<=240+1e-8&&cut[3]<=140+1e-8);
    });
    assert.ok(scales.every(s=>Math.abs(s-scales[0])<1e-10));
  }
});
