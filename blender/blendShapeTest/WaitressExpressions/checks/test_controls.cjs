const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
const ids={},buttons=[];let t=0,callback;
function element(){return {children:[],append(...kids){this.children.push(...kids)},setAttribute(k,v){this[k]=v},click(){this.onclick()}}}
const ctx={document:{getElementById(id){return ids[id]??=element()},createElement:element,querySelectorAll:()=>[...ids.mainActions.children,...ids.tests.children],addEventListener(){}},Image:class{},performance:{now:()=>t},requestAnimationFrame:f=>(callback=f,1),cancelAnimationFrame:()=>{},Buffer,assert};
ctx.document.getElementById('rate').value='1';ctx.document.getElementById('loop').checked=true;
vm.createContext(ctx);vm.runInContext(html.match(/<script>([\s\S]*)<\/script>/)[1],ctx);
const run=s=>vm.runInContext(s,ctx);
for(let i=0;i<6;i++){
 run('document.querySelectorAll(".actions button")['+i+'].click()');t+=250;callback(t);
 assert(run('playing&&frame>0'));run('el("prev").click()');assert(!run('playing'));
 run('el("seek").value=clips[active].cover+1;el("seek").oninput({target:el("seek")})');
 assert(run('frame===clips[active].cover'));assert(run('el("face").src.startsWith("data:image/jpeg;base64,")'));
}
run('el("loop").checked=false;selectClip(2,false);show(35);play()');t+=250;callback(t);assert(run('!playing&&frame===36'));
run('el("loop").checked=true;play()');t+=250;callback(t);assert(run('playing&&frame===5'));
console.log(run('clips.map(c=>c.name+" "+c.frames.length).join(", ")'));
