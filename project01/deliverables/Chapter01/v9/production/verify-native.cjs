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

module.exports={sections,decode,validateScene,readZ,compress,sha,bytes,json,disk,chapter,root,name,target,lobby,plan}
if(require.main===module){
const pkg=bytes(target), sectionsById=sections(pkg)
const extract=key=>decode(readZ(sectionsById.get(key).raw))
const scene=extract(0x72).resource_object
const report={target,hash:sha(pkg),sections:sectionsById.size,scene:Object.fromEntries(Object.entries(scene).map(([k,v])=>[k,v.length])),clock:extract(0x63),outline:extract(0x1a).post_style.post_style_type}
const dep=extract(0x74)
report.missingModels=plan.models.filter(id=>!dep.editor_model.includes(id))
report.missingEffects=Object.keys(plan.effects).filter(id=>!dep.editor_effect.includes(+id))
console.log(report)
validateScene(sectionsById.get(0x72).raw)
check.equal(report.missingModels.length+report.missingEffects.length,0)
fs.writeFileSync(disk('verified-runtime-native.json'),JSON.stringify(report,null,2))
}
