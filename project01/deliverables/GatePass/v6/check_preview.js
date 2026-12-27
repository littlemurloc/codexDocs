const fs = require('node:fs'), vm=require('node:vm'),assert=require('node:assert/strict');
function element(name){
  return {name,style:{},children:[],attrs:{},append(...xs){this.children.push(...xs)},setAttribute(k,v){this.attrs[k]=v}}
}
for (const name of ['GateWalk','Example','Outpost']) {
  const html=fs.readFileSync(__dirname+'/exports/'+name+'/preview.html','utf8');
  const elements={};
  const document={getElementById(id){return elements[id]??=element(id)},createElementNS(_,n){return element(n)},createElement:element,
      querySelectorAll(){return elements.layers.children.map(l=>l.children[0])}};
  vm.runInNewContext(html.match(/<script>([\s\S]*)<\/script>/)[1],{document},{timeout:1500});
  const boxes=document.querySelectorAll();
  assert.equal(boxes.length,5);
  boxes[0].checked=false;boxes[0].onchange();
  assert.equal(elements.map.children[1].style.display,'none');
  elements.reset.onclick();assert.equal(elements.map.children[1].style.display,'');
  const dots=elements.map.children.at(-1).children;
  assert.equal(dots.length,{GateWalk:15,Example:16,Outpost:29}[name]);
  dots[0].onclick({stopPropagation(){}});
  assert.ok(elements.info.textContent.includes('ID'));
  assert.ok(elements.map.children[3].children[0].attrs.points.length);
  console.log(name,elements.metrics.textContent);
}
