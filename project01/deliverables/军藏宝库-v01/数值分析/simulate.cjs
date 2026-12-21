// node simulate.cjs [map3 folder] [samples] [seed]  |  Node 22+
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const map=process.argv[2]||'D:/littl/testTempFile/ProjectMonster02/maps/map3', N=+(process.argv[3]||20000), seed=+(process.argv[4]||20261219);
assert(N>=100 && Number.isInteger(N));
function read(p){return JSON.parse(fs.readFileSync(path.join(map,p),'utf8').replace(/^\uFEFF/,''))}
function table(name){return read('tables/'+name+'.json').table_data.data.slice(2)}
const t=s=>table('军藏_'+s),pools=t('宝箱池'),items=t('藏品'),tiers=t('品质兑换'),relics=t('遗物'),rates=t('遗物品质');
const milestones=Object.fromEntries(t('单池累计奖励').map(r=>[r[0],+r[1]]));
const threshold=+Object.fromEntries(t('规则'))['高难每券胜场'],attr=t('属性上限'),caps=attr.map(r=>+r[3]),den=attr.map((r,j)=>+r[2]/(j===2?1:100));
assert.equal(threshold,3);assert.equal(items.length,36);assert.equal(relics.length,40);
assert.equal(+Object.fromEntries(t('规则'))['遗物单抽券'],1);
const regular=table('关卡介绍奖励表'),star=table('关卡介绍星级奖励表'),w=table('关卡怪物部署表-关卡1-出怪表'),gold=table('波次货币奖励表');
const res={},lang=read('zhlanguage.json');
function reward(id,kind){
 if(!id)return 0;
 let name=lang[read('editor_table/modifierall/'+id+'.json').name];
 const tr=Object.values(read('modifier/'+id+'.json').trigger_dict).find(v=>v.event[0].event_type==='OBTAIN_MODIFIER');
 const fn=tr.action[0].args_list[0],key=fn.args_list[1].args_list[0],amount=fn.args_list[2].args_list[0];
 assert.equal(fn.sub_type,'f07ea05beb8311ef9dd8c9d99dd9e729');assert.equal(name,kind+'×'+amount);
 res[kind]??=key;assert.equal(key,res[kind]);return amount;
}
let tickets=0,rt=0,h=0,totalW=0;
const stages=regular.slice(0,15).map((r,i)=>{
 const s=star[i],n=i+1;for(const a of [r,s])assert.deepEqual(a.slice(0,3),[String(n),'1',String(n)]);
 const waves=w.filter(x=>+x[1]===n).length;
 assert.equal(waves,gold.filter(x=>+x[1]===1&&+x[2]===n).length);
 const base=reward(r[10],'寻宝券'),first=reward(s[12],'寻宝券'),once=reward(s[13],'遗物券'),tri=reward(s[14],'遗物券'),high=reward(r[13],'遗物券');
 tickets+=base+first;h+=high;rt+=once+tri+(high && h%threshold===0?1:0);totalW+=waves;
 return {n,waves,base,first,once,tri,high,tickets,rt,totalW};
});
assert.notEqual(...Object.values(res));assert.deepEqual([tickets,rt,h,totalW],[134,24,5,189]);
const grade=items.map(x=>tiers.findIndex(t=>t[0]===x[3])),max=grade.map(g=>+tiers[g][1]),cost=grade.map(g=>+tiers[g][2]),recycle=grade.map(g=>+tiers[g][3]),inc=items.map(x=>x.slice(4,8).map(Number));
const byGrade=Array.from({length:36},(_,j)=>j).sort((a,b)=>grade[b]-grade[a]||a-b);
const total=max.reduce((a,b)=>a+b,0),raw=caps.map((_,j)=>items.reduce((s,x,i)=>s+inc[i][j]*max[i],0)/den[j]);
const pool=pools.map((r,i)=>{
 assert.deepEqual(r.slice(3,5).map(Number),[1,10]);
 let end=0;const cum=tiers.map((_,g)=>end+=+r[8+g]);assert.equal(end,10000);
 const cand=tiers.map((_,g)=>grade.flatMap((v,k)=>v===g&&+items[k][2]===i+1?[k]:[]));
 for(let j=0;j<5;j++)if(+r[8+j])assert(cand[j].length);
 const p=(+r[11]+ +r[12])/10000,k=+r[6],freq=p/(1-(1-p)**k),forced=freq*(1-p)**(k-1);
 const effective=tiers.map((_,g)=>+r[8+g]/10000*(1-forced)+forced*(g===4?r[7]/10000:g===3?1-r[7]/10000:0));
 return {title:r[1],unlock:+r[2],points:+r[5],pity:k,ur:+r[7],cum,cand,effective,forced,overflow:+r[5]+effective.reduce((s,x,g)=>s+x*tiers[g][3],0)};
});
assert.deepEqual(pool.map(p=>p.unlock),[0,30,100]);
function random(init){
 let a=init|0;return ()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296}
}
const qs=a=>{a.sort((x,y)=>x-y);return [.1,.5,.9,.95].map(p=>a[Math.ceil(a.length*p)-1]||null)};
const checkpoints=[1,10,20,30,40,50,60,70,80,90,100,110,120,130,134,140,150,160,180,200,220,240,260,280,300,320,340,360,380,400,420,440,460,480,500,502,550,594,600,638,700,764,800,900,1000];
function simulate(route,buy,single=true,urprice=1200,cheap=false,armor=false){
 const order=cheap?Array.from({length:36},(_,j)=>j).sort((a,b)=>grade[a]-grade[b]||a-b):byGrade;
 const latest=route===0,limit=buy?2000:latest?1000:12000;
 const prices=cost.map((c,i)=>grade[i]===4?urprice:c);
 const curve=checkpoints.map(n=>({n,owned:0,paid:0,pts:0,back:0,dup:0,ur:0,drawUR:0,all:0,cap:0,full:0,cap4:[0,0,0,0],attr:[0,0,0,0]}));
 const times=[[],[],[],[],[],[],[]],pt100=[],pt134=[],pt600=[],balances=[],missing=new Array(36).fill(0);
 let nMiss=0,missOld=0;
 for(let idx=0;idx<N;idx++){
  const rng=random((seed+Math.imul(idx+1,0x9e3779b9))|0);
  const bag=new Uint8Array(36),counters=[0,0,0],pity=[0,0,0],val=[0,0,0,0];
  let type=0,pieces=0,pts=0,back=0,dupes=0,ur=0,natural=0,bought=0,next=0,mask=0;
  function take(id){if(!bag[id])type++;bag[id]++;pieces++;if(grade[id]===4)ur++;const a=inc[id];for(let j=0;j<4;j++)val[j]+=a[j];if(armor&&[1,4,7].includes(id))val[2]++}
  for(let n=1;n<=limit;n++){
   const k=n<=30?0:n<=100?1:latest?2:n<=200?2:n<=270?0:n<=300?1:Math.floor((n-301)/10)%3;
   const p=pool[k];let g=0;
   if(single&&n===1)g=3;
   else if(pity[k]+1>=p.pity)g=rng()*10000<p.ur?4:3;
   else {const r=rng()*10000;while(r>=p.cum[g])g++}
   pity[k]=g>=3?0:pity[k]+1;
   const c=p.cand[g],id=c[Math.floor(rng()*c.length)];
   if(g===4)natural++;
   pts+=p.points+(milestones[++counters[k]]||0);
   if(bag[id]===max[id]){dupes++;back+=recycle[id];pts+=recycle[id]}else take(id);
   if(n===100)pt100.push(pts);
   // Buy only after the corresponding draw completes. At 100 all three pools are open.
   if(buy&&n>=100&&n%10===0&&pieces<total){
    for(const i of order)if(!bag[i]){
     if(pts<prices[i])break;pts-=prices[i];take(i);bought++;
    }
    if(type===36)for(const i of order){
     while(bag[i]<max[i]&&pts>=prices[i]){pts-=prices[i];take(i);bought++}
     if(bag[i]<max[i])break;
    }
   }
   if(n===134)pt134.push(pts);
   if(n===600)pt600.push(pts);
   if(!(mask&1)&&type===36){mask|=1;times[0].push(n)}
   if(!(mask&4)&&pieces===total){mask|=4;times[2].push(n);balances.push(pts)}
   if(!(mask&2)){
    for(let j=0;j<4;j++)if(!(mask&(8<<j))&&val[j]>=caps[j]){times[j+3].push(n);mask|=8<<j}
    if((mask&120)===120){mask|=2;times[1].push(n)}
   }
   if(n===134){if(type<36)nMiss++;if(bag.slice(0,12).includes(0))missOld++;for(let j=0;j<36;j++)if(!bag[j])missing[j]++}
   if(next<curve.length&&curve[next].n===n){
    const o=curve[next++];o.owned+=type;o.pts+=pts;o.paid+=bought;o.back+=back;o.dup+=dupes;o.ur+=ur>0;o.drawUR+=natural>0;o.all+=type===36;o.cap+=!!(mask&2);o.full+=pieces===total;
    for(let j=0;j<4;j++){o.cap4[j]+=val[j]>=caps[j];o.attr[j]+=Math.min(val[j],caps[j])/den[j]}
   }
   if(n>=1000 && pieces===total)break;
  }
 }
 for(const o of curve)for(const [k,x]of Object.entries(o))if(k!=='n')o[k]=Array.isArray(x)?x.map(y=>+(y/N).toFixed(6)):+(x/N).toFixed(6);
 return {route,buy,single,urprice,cheap,armor,limit,curve,seen:times.map(a=>a.length),q:times.map(a=>{while(a.length<N)a.push(Infinity);return qs(a)}),p100:qs(pt100),p134:qs(pt134),p600:qs(pt600),balances:qs(balances),missOld:missOld/N,missing:missing.map((v,i)=>[items[i][1],v/N]).sort((a,b)=>b[1]-a[1]).slice(0,6)};
}
assert.deepEqual([1,4,7].map(i=>items[i][1]),['玄铁护符','屯田竹简','连营旗鼓']);
const result=[[0,false],[1,false],[0,true],[1,true],[1,true,false],[1,true,true,1500],[1,true,true,1200,true],[1,true,true,1200,false,true]].map(args=>simulate(...args));
const relicCurve=[];
{
 const rng=random(seed);let weights=rates.map(r=>+r[1]);
 const amounts=rates.map(r=>relics.filter(v=>v[2]===r[0]).length);
 assert.deepEqual(amounts,[10,10,10,10]);
 for(let i=0;i<N;i++){
  let left=amounts.slice();
  for(let j=1;j<=40;j++){
   let x=rng()*weights.reduce((s,w,k)=>s+(left[k]?w:0),0);
   for(let k=0;k<4;k++)if(left[k]&&(x-=weights[k])<0){left[k]--;break}
   const r=relicCurve[j-1]??={n:j,count:[0,0,0,0],ur:0};for(let k=0;k<4;k++)r.count[k]+=10-left[k];r.ur+=left[3]<10;
  }
 }
 for(const r of relicCurve){r.ur/=N;r.count=r.count.map(x=>x/N)}
}
const data={N,seed,stages,threshold,total,raw,pool,caps:caps.map((c,i)=>c/den[i]),relicCurve,result};
for(let r of result) console.log(r.route,r.buy,r.single,r.urprice,r.q.slice(0,3),r.seen.slice(0,3));
console.log('max',total,raw,'rate',pool.map(x=>x.effective),'relic',relicCurve[23]);
fs.writeFileSync(path.join(__dirname,'results.json'),JSON.stringify(data));
const template=fs.readFileSync(path.join(__dirname,'report.template'),'utf8');
fs.writeFileSync(path.join(__dirname,'军藏宝库数值评审.html'),template.replace('__MODEL__',()=>JSON.stringify(data)));
