"""Build the editor hierarchy from the same samples used to export the action FBX."""
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
clips=[
    dict(id='Grin',name='露齿坏笑',start=1,end=33,peak=15),
    dict(id='Sob',name='夸张大哭',start=33,end=69,peak=47),
    dict(id='HalfBlink',name='半闭眼',start=70,end=107,peak=86),
    dict(id='HalfJaw',name='半张嘴',start=108,end=145,peak=124),
    dict(id='SingleCorner',name='单侧提嘴角',start=146,end=183,peak=162),
]
clips+=json.loads((root/'source/nine_clips.json').read_text(encoding='utf8'))
weights=json.loads((root/'checks/maya_action_weights.json').read_text(encoding='utf8'))
regions={
    'UpperLip':'Mouth','LowerLipChin':'Mouth','Corner_L':'Mouth','Corner_R':'Mouth',
    'Cheek_L':'Cheeks','Cheek_R':'Cheeks','NosePhiltrum':'Nose',
    'UpperLid_L':'Eyelids','UpperLid_R':'Eyelids','LowerLid_L':'Eyelids','LowerLid_R':'Eyelids',
}
parts={}
for mesh,rows in weights.items():
    if mesh.endswith('_channels'):
        continue
    for channel,column in zip(weights[mesh+'_channels'],zip(*rows)):
        if mesh=='Body':
            part=channel.rsplit('__',1)[1]
            region=regions[part]
        elif mesh.startswith('Lashes_'):
            region,part='Eyelids',mesh
        elif mesh.startswith('Brow_'):
            region,part='Brows',mesh
        elif mesh.startswith(('Tear_','Spiral_')):
            region,part='Effects',mesh
        elif mesh.startswith('Eye_'):
            region,part='Gaze',mesh
        else:
            region,part='Oral',mesh
        parts[(mesh,channel)]=(region,part,column)

contributions={(mesh,ch):[0.0]*453 for mesh,ch in parts}
for clip in clips:
    start,end=clip['start'],clip['end']
    parts_active={key:(region,part,values[start-1:end]) for key,(region,part,values) in parts.items()
                  if any(abs(v)>1e-8 for v in values[start-1:end]) and not (clip['id']=='Grin' and (key[1].startswith('Sob') or key[0].startswith('Tear_')))}
    if clip['id']=='Sob':
        start=32;clip['start']=start
        parts_active={key:(region,part,parts[key][2][start-1:end]) for key,(region,part,_) in parts_active.items()}
    width=end-start+1
    # A single action envelope can drive time-varying component ratios such as tears.
    envelope=[max(abs(col[i]) for _,_,col in parts_active.values()) for i in range(width)]
    peak=max(envelope)
    clip['timeline']=[round(v/peak,8) for v in envelope]
    clip['regions']={}
    for (mesh,ch),(region,part,column) in parts_active.items():
        profile=[round(sample/envelope[i]*peak,8) if envelope[i] else 0 for i,sample in enumerate(column)]
        clip['regions'].setdefault(region,{}).setdefault(part,[]).append([mesh,ch,profile])
        for i,(w,p) in enumerate(zip(clip['timeline'],profile),start-1):
            contributions[mesh,ch][i]+=w*p

    # Constant ratios stay freely editable throughout the clip, including its zero-weight boundary.
    for group in clip['regions'].values():
        for entries in group.values():
            for _,_,profile in entries:
                for i,v in enumerate(profile):
                    if not envelope[i]:
                        j=min((t for t,v in enumerate(envelope) if v),key=lambda t:abs(t-i))
                        profile[i]=profile[j]

max_error=max(abs(a-b) for key,values in contributions.items() for a,b in zip(values,parts[key][2]))
assert max_error<1e-6,max_error
(root/'Maya/ActionRig/action_controls.json').write_text(
    json.dumps(dict(frame_end=453,clips=clips),ensure_ascii=False,separators=(',',':')),encoding='utf8')
print('Validated decomposition:',len(clips),'actions,',len(parts),'targets, max frame error',max_error)

