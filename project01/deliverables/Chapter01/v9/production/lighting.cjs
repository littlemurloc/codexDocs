const fs=require('node:fs'),check=require('node:assert/strict')
const {sections,decode,validateScene,readZ,compress,sha,bytes,json,disk,chapter,root,name,target,plan}=require('./verify-native.cjs')
const stage=disk('lighting/') , mode=process.argv[2]
check(['stage','verify'].includes(mode))
const dir=mode==='stage'?stage:chapter
const readSection=(s,k)=>readZ(s.get(k).raw)
const double=(v)=>{const b=Buffer.alloc(9);b[0]=203;b.writeDoubleBE(v,1);return b}
const text=s=>{const b=Buffer.from(s);check(b.length<32);return Buffer.concat([Buffer.from([160+b.length]),b])}
function frameData(curve){
  check.equal(Object.keys(curve).length,25)
  const parts=[Buffer.from([222,0,25])]
  for(let h=0;h<=24;h++){
    const f=curve[h],keys=Object.keys(f)
    check.equal(h,f.time)
    check([1,7].includes(keys.length))
    parts.push(Buffer.from([h,128+keys.length]))
    for(const k of keys){
      parts.push(text(k))
      if(k==='time')parts.push(Buffer.from([f.time]))
      else if(k==='SunColor'||k==='SkyLightBaseColor'){
        const rgb=f[k].items
        check.equal(rgb.length,k==='SunColor'?3:4)
        parts.push(Buffer.from([145+rgb.length]),...rgb.map(double),Buffer.from([196,1,17]))
      }else{
        check(['SkyLightIntensityScale','SunColorIntensity','Longitude','RotationY'].includes(k))
        parts.push(double(f[k]))
      }
    }
  }
  return Buffer.concat(parts)
}
function template(id,curve){
  const k=Buffer.alloc(5);k[0]=206;k.writeUInt32BE(id,1)
  return Buffer.concat([k,frameData(curve)])
}
function setField(buf,key,from,to){
  const tag=Buffer.concat([text(key),double(from)])
  const pos=buf.indexOf(tag)
  check(pos>=0 && pos===buf.lastIndexOf(tag))
  double(to).copy(buf,pos+tag.length-9)
}
function validate(s){
  const fx=decode(readSection(s,26)),tod=decode(readSection(s,134))
  const clock=decode(readSection(s,99))
  check.equal(clock.init_time,16.75);check.equal(clock.time_speed,8)
  check.equal(fx.env_time_of_day.time_of_day_template,300002)
  check.equal(fx.post_style.post_style_type,0)
  check.equal(fx.sky_light.sky_light_enable_time_of_day,true)
  check.equal(fx.bloom.bloom_open,false);check.equal(fx.hdr.hdr_open,false)
  check.equal(fx.color_grading.total_control,0.25)
  check.equal(fx.surface_highlight.surface_highlight_intensity,0.22)
  const src=json(dir+'todtemplate.json')
  check.deepEqual(Object.keys(tod),['300002','300004'])
  for(const k in src){
    check.equal(Object.keys(tod[k]).length,25)
    for(const h in src[k]){
      const got=tod[k][h],want=src[k][h]
      check.deepEqual(Object.keys(got),Object.keys(want))
      for(const key in want){
        if(want[key]?.__tuple__){
          check.deepEqual(got[key].at(-1),Buffer.from([17]))
          check.deepEqual(got[key].slice(0,-1),want[key].items)
        }else check.equal(got[key],want[key])
      }
    }
  }
  validateScene(s.get(0x72).raw)
  const dep=decode(readSection(s,0x74))
  check(plan.models.every(x=>dep.editor_model.includes(x)))
  check(Object.keys(plan.effects).every(x=>dep.editor_effect.includes(+x)))
  const preset=tod[300002],mix=k=>preset[16][k]*0.625+preset[18][k]*0.375
  return {mode,activeTemplate:300002,lightingKeys:Object.values(preset).filter(f=>f.SunColor).length,
    sunAtStartLinearEstimate:mix('SunColorIntensity'),skyAtStartLinearEstimate:mix('SkyLightIntensityScale'),
    grading:fx.color_grading.total_control,highlight:fx.surface_highlight.surface_highlight_intensity,objects:23,clientTest:false}
}
if(mode==='stage'){
  const b=bytes(target),s=sections(b)
  check.equal(s.size,81)
  const original=readSection(s,0x86)
  const next=json(stage+'todtemplate.json')
  check(original.equals(Buffer.concat([Buffer.from([129]),template(300004,next[300004])])))
  const tod=Buffer.concat([Buffer.from([130]),template(300002,next[300002]),original.subarray(1)])
  const post=readSection(s,26),settings=json(stage+'engineeffectdata.json')
  setField(post,'total_control',1,settings.color_grading.total_control)
  setField(post,'surface_highlight_intensity',0.5,settings.surface_highlight.surface_highlight_intensity)
  const header=Buffer.from(b.subarray(0,48+s.size*6))
  const chunks=[header]
  for(const [id,{off,raw}] of s){
    const value=id===134?compress(tod):id===26?compress(post):raw
    if(value!==raw)header.writeUInt32BE(value.length,off+2)
    chunks.push(value)
  }
  const delta=chunks.reduce((n,v)=>n+v.length,0)-b.length
  header.writeUInt32BE(b.readUInt32BE(18)+delta,18)
  const updated=Buffer.concat(chunks),fresh=sections(updated)
  check.deepEqual([...s.keys()].filter(k=>!s.get(k).raw.equals(fresh.get(k).raw)),[134,26])
  check.deepEqual([...s.keys()],[...fresh.keys()])
  check.equal(updated.length-b.length,updated.readUInt32BE(18)-b.readUInt32BE(18))
  check.equal(sha(readSection(fresh,134)),sha(tod))
  fs.writeFileSync(stage+name,updated)
}
const pkg=bytes(dir+name)
const status=validate(sections(pkg))
status.sha256=sha(pkg)
if(mode==='verify'){
  check.equal(status.sha256,json(stage+'plan.json').after[name])
  status.unchangedSections=79
  fs.writeFileSync(stage+'verified.json',JSON.stringify(status,null,2))
}
console.log(status)
