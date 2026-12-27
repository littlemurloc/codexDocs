// Offline repair of the four scene-related data sections in the already-built
// ProjectMonster02 chapter. Everything else, including the lobby, stays intact.
const fs = require('node:fs'), path = require('node:path'), z = require('node:zlib')
const check = require('node:assert/strict'), crypto = require('node:crypto')
const bytes = f=>fs.readFileSync(f)
const json = f=>JSON.parse(bytes(f))
const sha = b=>crypto.createHash('sha256').update(b).digest('hex')
const disk = (name)=>path.join(__dirname,name)
const root = 'D:/littl/testTempFile/ProjectMonster02'
const chapter = root+'/maps/EntryMap/'
const trial = path.resolve(__dirname,'../../../../tmp/Y3BridgeLab/EmbersLab/maps/EntryMap')
const name = '327119510227746885242211699620585690777.gmp'
const target = chapter+name
const lobby = root+'/maps/map3/330915890088131592703835134047003632838.gmp'
const placement = json(disk('../placed.json'))
const plan = json(disk('migration.json'))
const sourceHash = 'c82cc85bf87cde530d088e5c8724c0126ba33e9b1bc13e4705f8560c210d743d'
const previous = disk('EntryMap-before-runtime-fix.gmp')
const stage = disk('EntryMap-checked.gmp')
const ids = [0x72,0x74,0x63,0x1a]
const readZ = b=>z.zstdDecompressSync(b,{maxOutputLength:16*1024*1024})
const compress = b=>z.zstdCompressSync(b)
function sections(b) {
  check.equal(b.subarray(0,16).toString('hex'),'f618ed0f426a11ef9680e8c829c05699')
  check.equal(b.readUInt16BE(16),73)
  const count=b.readUInt16BE(46), list=new Map()
  let at=48+6*count
  for(let i=0;i<count;i++){
    const off=48+6*i, key=b.readUInt16BE(off), len=b.readUInt32BE(off+2)
    let end=at+(len&0x7fffffff)
    if(len>=0x80000000)end+=4+b.readUInt32BE(end)
    check(!list.has(key)&&end<=b.length)
    if(ids.includes(key))check(len<0x80000000)
    list.set(key,{off,raw:b.subarray(at,end)})
    at=end
  }
  check.equal(at,b.length)
  return list
}
// Decode the Y3 MessagePack scene and resource lists without executing project code.
function decode(b) {
  let p=0
  function take(n){const q=p;p+=n;check(p<=b.length);return b.subarray(q,p)}
  const uint=n=>take(n).readUIntBE(0,n)
  const array=n=>Array.from({length:n},item)
  function obj(n){const v=Object.create(null);for(let i=0;i<n;i++){const k=item();check(!Object.hasOwn(v,k));v[k]=item()}return v}
  function item(){
    const t=uint(1)
    if(t<128)return t
    if(t>=224)return t-256
    if(t<144)return obj(t&15)
    if(t<160)return array(t&15)
    if(t<192)return take(t&31).toString()
    switch(t){
      case 192:return null
      case 194:return false
      case 195:return true
      case 196:return take(uint(1))
      case 202:return take(4).readFloatBE()
      case 203:return take(8).readDoubleBE()
      case 204:case 205:case 206:return uint(1<<(t-204))
      case 208:case 209:case 210:{const n=1<<(t-208);return take(n).readIntBE(0,n)}
      case 217:case 218:return take(uint(1<<(t-217))).toString()
      case 220:return array(uint(2))
      case 222:return obj(uint(2))
      default:throw Error('Unexpected token '+t+' at '+p)
    }
  }
  const result=item();check.equal(p,b.length);return result
}
function validateScene(raw){
  const o=decode(readZ(raw)).resource_object
  check.deepEqual(Object.keys(o),['16777216','33554432'])
  const rows=Object.values(o).flat()
  check.equal(o[16777216].length,12);check.equal(o[33554432].length,11)
  check.deepEqual(rows.map(x=>x.name).sort(),Object.keys(placement).sort())
  for(const x of rows){
    const y=placement[x.name]
    check.equal(x.id,y.id);check.equal(x.type,y.type);check.equal(x.entity_id,+y.model_id)
    for(const [a,b] of [[x.pos,y.pos_m],[x.scale,y.scale]]){
      check.equal(a.length,4);check.deepEqual(a[3],Buffer.from([17]));check(b.every((v,i)=>Math.abs(v-a[i])<0.002))
    }
  }
}
function dependencies(b){
  const old=decode(b)
  for(const [k,needed] of [['editor_model',plan.models],['editor_effect',Object.keys(plan.effects).map(Number)]]){
    const v=old[k], n=v.length, add=needed.filter(x=>!v.includes(x))
    check.equal(add.length,needed.length)
    check.deepEqual(v.at(-1),Buffer.from([17]))
    const pos=b.indexOf(k)+k.length, end=b.indexOf(Buffer.from([196,1,17]),pos)
    check.equal(b[pos],220);check.equal(b.readUInt16BE(pos+1),n)
    const ids=add.map(x=>{const a=Buffer.alloc(5);a[0]=206;a.writeUInt32BE(x,1);return a})
    b=Buffer.concat([b.subarray(0,end),...ids,b.subarray(end)])
    b.writeUInt16BE(n+add.length,pos+1)
    v.splice(n-1,0,...add)
  }
  check.deepEqual(decode(b),old)
  return b
}
function repair(before){
  check.equal(sha(before),sourceHash)
  const lab=bytes(path.join(trial,name))
  check.equal(sha(lab),'e4684319288eb7b58cbc882d09d5ea77ccf9c48158d1a6cfa1d6dd04f0539205')
  const orig=sections(before), src=sections(lab)
  check.equal(orig.size,81)
  const dst=Buffer.from(before.subarray(0,48+6*orig.size)), data=[]
  check.deepEqual(Object.keys(decode(readZ(orig.get(0x72).raw)).resource_object),[])
  validateScene(src.get(0x72).raw)
  for(const [key,{off,raw}] of orig) {
    if(!ids.includes(key)){data.push(raw);continue}
    let next
    if(key===0x72)next=src.get(key).raw
    if(key===0x74)next=compress(dependencies(readZ(raw)))
    if(key===0x63){
      const b=readZ(raw), pos=b.indexOf('init_time')+9
      check.equal(b[pos],203);check.equal(b.readDoubleBE(pos+1),8)
      b.writeDoubleBE(16.75,pos+1)
      check.equal(JSON.stringify(decode(b)),JSON.stringify(json(chapter+'envtime.json')))
      next=compress(b)
    }
    if(key===0x1a){
      const b=readZ(raw),pos=b.indexOf('post_style_type')+15
      check.equal(b[pos],4);check.equal(decode(b).post_style.post_style_type,4)
      b[pos]=0;check.equal(decode(b).post_style.post_style_type,0)
      next=compress(b)
    }
    dst.writeUInt32BE(next.length,off+2)
    data.push(next)
  }
  const fixed=Buffer.concat([dst,...data])
  // Retain the exact pre-existing difference between the sublevel header and
  // the shared sections Y3 updated while running map3.
  dst.writeUInt32BE(before.readUInt32BE(18)+fixed.length-before.length,18)
  dst.copy(fixed)
  return fixed
}
function validate(before,b){
  const a=sections(before),s=sections(b)
  check.deepEqual([...s.keys()],[...a.keys()])
  const changed=[...a.keys()].filter(k=>!a.get(k).raw.equals(s.get(k).raw))
  check.deepEqual(changed.sort(),[...ids].sort())
  check.equal(b.length-before.length,b.readUInt32BE(18)-before.readUInt32BE(18))
  check.equal(sha(bytes(lobby)),'83c5c729816b5be70ea0a18056c68d91d69fa4c6cd38d11ddfa515f883af70de')
  check.equal(sha(bytes(chapter+'resourceobjectdata.data')),plan.after['maps/EntryMap/resourceobjectdata.data'])
  check(bytes(chapter+'resourceobjectdata.data').equals(bytes(path.join(trial,'resourceobjectdata.data'))))
  validateScene(s.get(0x72).raw)
  const dep=decode(readZ(s.get(0x74).raw))
  for(const id of plan.models)check(dep.editor_model.includes(id))
  for(const id of Object.keys(plan.effects))check(dep.editor_effect.includes(+id))
  check.equal(decode(readZ(s.get(0x63).raw)).init_time,16.75)
  check.equal(decode(readZ(s.get(0x1a).raw)).post_style.post_style_type,0)
  return {file:target,before:sha(before),after:sha(b),bytes:b.length,modelCount:12,effects:plan.effects,
    placed:23,unchangedSections:a.size-changed.length,lobbyUnchanged:true,engineTest:false}
}
const mode=process.argv[2]||'stage'
const before=bytes(mode==='verify'?previous:target)
const fixed=repair(before)
const report=validate(before,fixed)
if(mode==='stage'){
  fs.writeFileSync(stage,fixed)
  check(bytes(stage).equals(fixed))
}else if(mode==='apply'){
  check(bytes(stage).equals(fixed))
  const tasks=require('node:child_process').execFileSync('C:/Windows/System32/tasklist.exe',['/fo','csv','/nh'],{windowsHide:true}).toString()
  check(!/^"(editor|game_x64h|game_x64)\.exe"/im.test(tasks))
  fs.writeFileSync(previous,before,{flag:'wx'})
  check(bytes(previous).equals(before))
  const tmp=target+'.chapter1.tmp'
  fs.writeFileSync(tmp,fixed,{flag:'wx'})
  check(bytes(tmp).equals(fixed)&&bytes(target).equals(before))
  fs.renameSync(tmp,target)
}else check.equal(mode,'verify')
if(mode!=='stage'){
  const current=bytes(target)
  check(current.equals(fixed));validate(before,current)
  fs.writeFileSync(disk('runtime-check.json'),JSON.stringify(report,null,2))
}
console.log(mode,report)
