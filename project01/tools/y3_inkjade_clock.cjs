// ProjectMonster02 chapter 1, v73 only. Read the package and emit a candidate on stdout.
const assert=require('node:assert/strict')
const {sections,decode,readZ,compress,bytes,json,chapter,target}=require('../deliverables/Chapter01/v9/production/verify-native.cjs')
const src=bytes(target), s=sections(src), clock=readZ(s.get(99).raw)
const expected={init_time:17.5,time_speed:0}
assert.deepEqual({...decode(clock)},json(chapter+'envtime.json'))
assert.equal(decode(readZ(s.get(26).raw)).env_time_of_day.time_of_day_template,300002)
assert.equal(s.size,81)
if(['verify','after-play'].includes(process.argv[2])){
  assert.deepEqual({...decode(clock)},expected)
  console.log('Chapter 1 runtime clock 17:30, speed 0')
  if(process.argv[2]==='after-play'){
    // Y3 regenerates the ECA and UI sections on play. Keep the original receipt intact.
    const hash=buf=>require('node:crypto').createHash('sha256').update(buf).digest('hex')
    const path='tmp/ink-live-fix/stage/maps/EntryMap/'+require('node:path').basename(target)
    const staged=require('node:fs').existsSync(path)
      ? new Map([...sections(bytes(path))].map(([k,v])=>[k,hash(v.raw)]))
      : new Map(require('../deliverables/InkJade-clock-sections.json').sections)
    assert.deepEqual([...s.keys()],[...staged.keys()])
    const changed=[...s.keys()].filter(k=>hash(s.get(k).raw)!==staged.get(k))
    assert(changed.every(k=>[6,10,96].includes(k)),JSON.stringify(changed))
    const eca=require('node:zlib').zstdDecompressSync(s.get(6).raw,{maxOutputLength:64*1024*1024})
    const ui=readZ(s.get(10).raw)
    for(const term of ['show_equits_tips_23','详情目标单位','阵营技能'])assert(eca.includes(Buffer.from(term)))
    for(const term of ['阵位兵种','阵营技能','单位选择信息展示','英雄队伍信息02'])assert(ui.includes(Buffer.from(term)))
    console.log('Y3 rebuilt sections',changed,'ECA and UI markers present')
  }
}else{
  assert.deepEqual({...decode(clock)},{init_time:16.75,time_speed:8})
  for(const [key,value] of Object.entries(expected)){
    const pos=clock.indexOf(key)+key.length
    assert.equal(clock[pos],203)
    clock.writeDoubleBE(value,pos+1)
  }
  const header=Buffer.from(src.subarray(0,48+6*s.size)), next=compress(clock)
  header.writeUInt32BE(next.length,s.get(99).off+2)
  header.writeUInt32BE(src.readUInt32BE(18)+next.length-s.get(99).raw.length,18)
  const buf=Buffer.concat([header,...Array.from(s,([k,v])=>k===99?next:v.raw)])
  const dst=sections(buf)
  assert.deepEqual([...s.keys()],[...dst.keys()])
  assert.deepEqual([...s.keys()].filter(k=>!s.get(k).raw.equals(dst.get(k).raw)),[99])
  assert.deepEqual({...decode(readZ(dst.get(99).raw))},expected)
  process.stdout.write(buf)
}
