// Read-only V9 baseline check. No editor, no lab copy, no game launch.
'use strict'
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict')
const {sections,decode,validateScene,readZ,sha,bytes,json,disk,chapter,root,name,target,plan}=require('./verify-native.cjs')
const bundle=bytes(target), current=sections(bundle), reference=sections(bytes(disk('lighting/'+name)))
const part=(list,k)=>decode(readZ(list.get(k).raw))
validateScene(current.get(0x72).raw)
const deps=part(current,0x74)
assert(plan.models.every(x=>deps.editor_model.includes(x)))
assert(Object.keys(plan.effects).every(x=>deps.editor_effect.includes(+x)))
for(const k of [0x86,0x1a,0x63]){
  assert.deepEqual(part(current,k),part(reference,k),'Chapter lighting/time differs in section '+k)
}
for(const f of ['todtemplate.json','engineeffectdata.json']){
  assert.deepEqual(json(chapter+f),json(disk('lighting/'+f)),f)
}
assert.deepEqual({...part(current,0x63)},json(chapter+'envtime.json'))
const changed=[...new Set([...current.keys(),...reference.keys()])].filter(k=>!current.get(k)?.raw.equals(reference.get(k)?.raw??Buffer.alloc(0)))
const report={target,hash:sha(bundle),sections:current.size,changedVsLightingBuild:changed.map(x=>'0x'+x.toString(16)),
  models:plan.models.length,effects:plan.effects,activeTemplate:part(current,26).env_time_of_day.time_of_day_template,
  grading:part(current,26).color_grading.total_control,highlight:part(current,26).surface_highlight.surface_highlight_intensity}
console.log(JSON.stringify(report))
