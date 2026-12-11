"""Import the Waitress FBX and install native Maya action/region/part controls.

Run in Maya's Python Script Editor, or drag this file into the Maya viewport.
No callbacks or plug-in nodes are required after saving the Maya scene.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

from maya import cmds, mel

ROOT = Path(__file__).resolve().parent
RIG_NAME = 'Waitress_ActionControls'


def _short(path):
    return path.rsplit('|',1)[-1].rsplit(':',1)[-1]


def _tokens(name):
    return re.sub(r'[^a-z0-9]','',_short(name).lower())


def _attr(node, name, lo=0, hi=1.5, default=1, label=None):
    cmds.addAttr(node, longName=name, niceName=label or name, attributeType='double',
                 minValue=lo, maxValue=hi, defaultValue=default, keyable=True)
    return node+'.'+name


def _multiply(name,a,b):
    node=cmds.createNode('multDoubleLinear',name=name)
    cmds.connectAttr(a,node+'.input1')
    cmds.connectAttr(b,node+'.input2')
    return node+'.output'


def _keys(plug, samples, start, bound=False):
    samples=list(samples)
    if bound:
        samples.insert(0,0);samples.append(0);start-=1
    if len(set(samples))==1:
        cmds.setAttr(plug,samples[0]);return
    # Preserve the original piecewise-linear curves and coalesce runs of equal slope.
    keep=[0]+[i for i in range(1,len(samples)-1)
              if abs(samples[i+1]-2*samples[i]+samples[i-1])>2e-10]+[len(samples)-1]
    for i in keep:
        cmds.setKeyframe(plug,time=start+i,value=samples[i])
    cmds.keyTangent(plug,edit=True,inTangentType='linear',outTangentType='linear')


def _targets(wanted, models):
    by_name=defaultdict(list)
    for transform in models:
        by_name[_short(transform)].append(transform)
    found={}
    for name,channels in wanted.items():
        objs=by_name[name]
        if len(objs)!=1:
            raise RuntimeError('Expected one imported mesh named {}, found {}.'.format(name,len(objs)))
        shapes=cmds.listRelatives(objs[0],shapes=True,noIntermediate=True,fullPath=True,type='mesh') or []
        history=cmds.listHistory(shapes,pruneDagObjects=True) if shapes else []
        deformers=cmds.ls(history or [],type='blendShape') or []
        aliases=[]
        for node in deformers:
            pairs=cmds.aliasAttr(node,query=True) or []
            aliases.extend((alias,node+'.'+plug) for alias,plug in zip(pairs[::2],pairs[1::2]))
        for ch in channels:
            token=_tokens(ch)
            exact=[plug for alias,plug in aliases if _tokens(alias)==token]
            match=exact or [plug for alias,plug in aliases if _tokens(alias).endswith(token)]
            if len(match)!=1:
                raise RuntimeError('Cannot resolve {}.{} in Maya. Available aliases: {}'.format(name,ch,[a for a,_ in aliases]))
            found[name,ch]=match[0]
    if len(set(found.values()))!=len(found):
        raise RuntimeError('Two channels resolved to the same blend-shape plug.')
    return found


def _lock_transform(node):
    for name in ('translateX','translateY','translateZ','rotateX','rotateY','rotateZ','scaleX','scaleY','scaleZ','visibility'):
        cmds.setAttr(node+'.'+name,lock=True,keyable=False,channelBox=False)


def _make_tree(spec, plugs):
    root='|'+_short(cmds.createNode('transform',name=RIG_NAME))
    _lock_transform(root)
    dest=defaultdict(list)
    for index,clip in enumerate(spec['clips'],1):
        action_name='Action_{:02d}_{}'.format(index,clip['id'])
        action=root+'|'+_short(cmds.createNode('transform',name=action_name,parent=root))
        _lock_transform(action)
        cmds.addAttr(action,longName='actionLabel',dataType='string')
        cmds.setAttr(action+'.actionLabel',clip['name'],type='string')
        cmds.setAttr(action+'.actionLabel',lock=True)
        strength=_attr(action,'Strength',hi=1.5,label='Overall strength')
        timeline=_attr(action,'ActionWeight',hi=1,default=0,label='Animation weight')
        _keys(timeline,clip['timeline'],clip['start'],bound=True)
        action_value=_multiply(action_name+'_Weight',timeline,strength)
        for region_name,parts in clip['regions'].items():
            region=action+'|'+_short(cmds.createNode('transform',name=region_name,parent=action))
            _lock_transform(region)
            region_gain=_attr(region,'Strength',label='Region strength')
            region_value=_multiply(action_name+'_'+region_name+'_Weight',action_value,region_gain)
            for part_name,entries in parts.items():
                part=region+'|'+_short(cmds.createNode('transform',name=part_name,parent=region))
                _lock_transform(part)
                part_gain=_attr(part,'Strength',label='Part strength')
                ceiling=_attr(part,'MaxWeight',hi=1.5,default=1.5,label='Maximum target weight')
                part_value=_multiply(action_name+'_'+part_name+'_Weight',region_value,part_gain)
                for i,(mesh,ch,profile) in enumerate(entries):
                    prefix='{}_{}_{}'.format(action_name,part_name,i+1)
                    source=_attr(part,'Profile'+str(i+1),hi=1,default=0,label='Source · '+ch)
                    _keys(source,profile,clip['start'])
                    # Keep authored ratios visible for inspection but avoid mixing them with the edit sliders.
                    cmds.setAttr(source,keyable=False,channelBox=False)
                    value=_multiply(prefix+'_Profile',part_value,source)
                    limit=cmds.createNode('clamp',name=prefix+'_Limit')
                    cmds.connectAttr(value,limit+'.inputR')
                    cmds.connectAttr(ceiling,limit+'.maxR')
                    dest[plugs[mesh,ch]].append(limit+'.outputR')
    for target,sources in dest.items():
        # Shared base morphs receive independent contributions from their actions.
        value=sources[0]
        if len(sources)>1:
            node=cmds.createNode('plusMinusAverage',name='ActionBlend')
            for i,source in enumerate(sources):
                cmds.connectAttr(source,node+'.input1D[{}]'.format(i))
            value=node+'.output1D'
        cmds.connectAttr(value,target,force=True)
    return root


def _verify_peaks(spec, plugs):
    for active in spec['clips']:
        frame=active['peak']
        expected=defaultdict(float)
        for clip in spec['clips']:
            if not clip['start']<=frame<=clip['end']:
                continue
            t=frame-clip['start']
            for parts in clip['regions'].values():
                for entries in parts.values():
                    for mesh,ch,profile in entries:
                        expected[mesh,ch]+=clip['timeline'][t]*profile[t]
        for key,plug in plugs.items():
            actual=cmds.getAttr(plug,time=frame)
            if abs(actual-expected[key])>2e-5:
                raise RuntimeError('Action rig check failed at frame {} for {}: {} / {}'.format(frame,plug,actual,expected[key]))

def install():
    """Import a new rig into the current Maya scene. Run once, preferably in an empty scene."""
    if cmds.ls(RIG_NAME,type='transform'):
        raise RuntimeError('Waitress action controls are already installed in this scene.')
    spec=json.loads((ROOT/'action_controls.json').read_text(encoding='utf-8'))
    fbx=ROOT/'Waitress_Expressions.fbx'
    if not fbx.is_file():
        raise RuntimeError('Missing '+str(fbx))
    cmds.loadPlugin('fbxmaya',quiet=True)
    cmds.undoInfo(openChunk=True,chunkName='Install Waitress Action Rig')
    try:
        cmds.currentUnit(time='film')
        mel.eval('FBXImportMode -v add; FBXImportShapes -v true;')
        mel.eval('FBXProperty Import|IncludeGrp|Animation -v true;')
        imported=cmds.file(fbx.as_posix(),i=True,type='FBX',returnNewNodes=True,
                           mergeNamespacesOnClash=False,namespace='WaitressAsset')
        models=cmds.ls(imported,long=True,type='transform') or []
        wanted=defaultdict(set)
        for clip in spec['clips']:
            for parts in clip['regions'].values():
                for entries in parts.values():
                    for mesh,ch,_ in entries:
                        wanted[mesh].add(ch)
        plugs=_targets(wanted,models)
        root=_make_tree(spec,plugs)
        _verify_peaks(spec,plugs)
        for node in cmds.ls(imported,type='file') or []:
            old=cmds.getAttr(node+'.fileTextureName') or ''
            candidates=[ROOT/'textures'/Path(old.replace(chr(92),'/')).name]
            if 'dizzy' in (old+node).lower() or 'spiral' in (old+node).lower():
                candidates.append(ROOT/'textures'/'DizzySpirals.png')
            for path in candidates:
                if path.is_file():
                    cmds.setAttr(node+'.fileTextureName',path.as_posix(),type='string');break
        cmds.playbackOptions(minTime=1,maxTime=spec['frame_end'],animationStartTime=1,animationEndTime=spec['frame_end'])
        cmds.currentTime(15)
        cmds.select(root,replace=True)
        print('Waitress action controls installed. Expand {} in the Outliner.'.format(root))
    except Exception:
        cmds.undoInfo(closeChunk=True)
        if cmds.undoInfo(query=True,state=True):
            try:
                cmds.undo()
            except RuntimeError:
                pass
        raise
    else:
        cmds.undoInfo(closeChunk=True)
    return root

def onMayaDroppedPythonFile(*_args,**_kwargs):
    install()


if __name__=='__main__':
    install()



