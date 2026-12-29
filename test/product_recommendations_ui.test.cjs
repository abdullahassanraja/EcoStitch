/* Actual target renderer with canvas spies; not browser visual acceptance. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const code=fs.readFileSync(path.join(__dirname,'../web/impact.js'),'utf8');
const render=code.match(/  function renderProductPanels\(product\)\{[\s\S]*?\n  async function showSelected/)[0].replace(/\n  async function showSelected$/,'');
const trace=code.match(/  function tracePattern[\s\S]*?\n  function drawLayout/)[0].replace(/\n  function drawLayout$/,'');
const overlay=code.match(/  function drawLayout[\s\S]*?\n  function renderProductPanels/)[0].replace(/\n  function renderProductPanels$/,'');
const products=JSON.parse(fs.readFileSync(path.join(__dirname,'../config/product_panels.json'),'utf8')).products.filter(p=>p.status==='active');
function context(){return {rectangles:[],paths:[],fills:[],labels:[],beginPath(){this.path=[];},moveTo(x,y){this.path.push([x,y]);},lineTo(x,y){this.path.push([x,y]);},closePath(){},stroke(){this.paths.push(this.path);},fill(){this.fills.push({color:this.fillStyle,path:this.path});},setLineDash(){},fillRect(...r){this.fills.push({color:this.fillStyle,r});},strokeRect(...r){this.rectangles.push(r);},fillText(text){this.labels.push(text);},save(){},translate(){},rotate(){},restore(){}};}

test('all product sizes render labelled white target patterns at one shared scale',()=>{
  for(const product of products){
    const canvases=[];
    function element(tag){
      const ctx=context();
      const node={children:[],attrs:{},append(...n){this.children.push(...n);},replaceChildren(){this.children=[];},setAttribute(k,v){this.attrs[k]=v;},getContext(){return ctx;}};
      if(tag==='canvas')canvases.push(node);
      return node;
    }
    const grid=element('div');
    vm.runInNewContext(trace+render+'\nrenderProductPanels(product);',{product,byId:()=>grid,document:{createElement:element}});
    assert.equal(grid.children.length,product.pieces.length);
    const scales=[];
    product.pieces.forEach((piece,i)=>{
      const card=grid.children[i],ctx=canvases[i].getContext('2d'),cut=ctx.rectangles[0],seam=ctx.rectangles[1];
      assert.equal(ctx.fills.length,1);assert.equal(ctx.fills[0].color,'#fff');
      assert.equal(card.children[0].textContent,`P${i+1} · ${piece.name} × ${piece.quantity}`);
      assert.match(card.children[2].textContent,/(Finished|Seam-line bounds) .* · Cut .* cm/);
      const scale=Math.min(240/Math.max(...product.pieces.map(p=>p.width_cm)),140/Math.max(...product.pieces.map(p=>p.height_cm)));
      if(piece.cut_outline){
        assert.equal(ctx.paths.length,2);assert.equal(ctx.paths[0].length,piece.cut_outline.length);
        const w=piece.width_cm*scale,h=piece.height_cm*scale;
        piece.cut_outline.forEach(([u,v],n)=>{
          assert.ok(Math.abs(ctx.paths[0][n][0]-((320-w)/2+u*w))<1e-8);
          assert.ok(Math.abs(ctx.paths[0][n][1]-((220-h)/2+v*h))<1e-8);
        });
      }else{
        assert.ok(Math.abs(cut[2]/cut[3]-piece.width_cm/piece.height_cm)<1e-10);
        scales.push(cut[2]/piece.width_cm);
        assert.ok(Math.abs((cut[2]-seam[2])/scale-2*piece.seam_allowance_cm)<1e-10);
        assert.ok(cut[2]<=240+1e-8&&cut[3]<=140+1e-8);
      }
    });
    assert.ok(scales.every(s=>Math.abs(s-scales[0])<1e-10));
  }
});

test('source overlay renders actual holes, numbered target outlines and readable assignments',()=>{
  const ctx=context(),canvas={width:640,getContext:()=>ctx},list={children:[],replaceChildren(){this.children=[];},append(n){this.children.push(n);}};
  const product={layout:[{id:'V1.C1:1',source_id:'V1',name:'Leg A',width_cm:20,height_cm:50,
    outline:[[0,0],[1,0],[1,1],[0,1]],holes:[[[.4,.6],[.6,.6],[.6,.8],[.4,.8]]],
    placements:[{piece_id:'1:1',name:'Body',x_cm:1,y_cm:2,width_cm:10,height_cm:10,cut_outline:[[0,0],[1,0],[.8,1],[0,1]]}]}]};
  vm.runInNewContext(trace+overlay+'\ndrawLayout(product);',{product,byId:id=>id==='idea-layout'?canvas:list,document:{createElement:()=>({})}});
  assert.equal(canvas.height,220);
  assert.ok(ctx.fills.some(f=>f.color==='#d9e2e8'));
  assert.ok(ctx.fills.some(f=>f.color==='#fff'&&f.path));
  const target=ctx.fills.find(f=>f.color==='#ccff00');assert.equal(target.path.length,4);
  const scale=155/50;assert.ok(Math.abs(target.path[0][1]-(40+2*scale))<1e-8);
  assert.ok(ctx.labels.includes('P1:1'));assert.match(list.children[0].textContent,/V1.C1:1 · Leg A: P1:1 Body/);
});
