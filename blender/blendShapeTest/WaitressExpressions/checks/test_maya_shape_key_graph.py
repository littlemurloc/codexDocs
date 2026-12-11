import json,sys,types,runpy,bisect
from pathlib import Path
root=Path(__file__).resolve().parents[1]
maya=types.ModuleType('maya');sys.modules['maya']=maya
class Graph:
    def __init__(self):
        self.nodes={};self.values={};self.inputs={};self.curves={}
    def createNode(self,kind,name,parent=None):
        path=parent+'|'+name if parent else ('|' if kind=='transform' else '')+name
        base=path;i=0
        while path in self.nodes:i+=1;path=base+str(i)
        self.nodes[path]=kind
        return path
    def addAttr(self,node,longName,**kw):
        assert node in self.nodes,node
        self.values[node+'.'+longName]=kw.get('defaultValue',0)
    def setAttr(self,p,*args,**kw):
        if args:self.values[p]=args[0]
    def setKeyframe(self,p,time,value):
        self.curves.setdefault(p,{})[time]=value
    def keyTangent(self,*args,**kw):pass
    def connectAttr(self,src,dst,**kw):self.inputs[dst]=src
    def getAttr(self,p,time):
        get=lambda plug:self.getAttr(plug,time)
        if p in self.inputs:return get(self.inputs[p])
        if p in self.curves:
            crv=self.curves[p];t=sorted(crv)
            b=bisect.bisect_right(t,time)
            if b==0:return crv[t[0]]
            if b==len(t):return crv[t[-1]]
            a=b-1
            return crv[t[a]]+(crv[t[b]]-crv[t[a]])*(time-t[a])/(t[b]-t[a])
        n,at=p.split('.',1)
        typ=self.nodes.get(n)
        if typ=='multDoubleLinear' and at=='output':return get(n+'.input1')*get(n+'.input2')
        if typ=='clamp' and at=='outputR':return min(get(n+'.maxR'),max(get(n+'.minR'),get(n+'.inputR')))
        if typ=='condition' and at=='outColorR':
            assert get(n+'.operation')==2
            return get(n+('.colorIfTrueR' if get(n+'.firstTerm')>get(n+'.secondTerm') else '.colorIfFalseR'))
        if typ=='plusMinusAverage' and at=='output1D':
            return sum(get(k) for k in self.inputs if k.startswith(n+'.input1D['))
        return self.values.get(p,0)
maya.cmds=Graph();maya.mel=types.ModuleType('mel')
api=runpy.run_path(str(root/'Maya/ShapeKeyRig/install_shape_key_rig.py'))
spec=json.loads((root/'Maya/ShapeKeyRig/action_controls.json').read_text(encoding='utf8'))
weights=json.loads((root/'checks/maya_weights.json').read_text())
plugs={(mesh,ch):mesh+'.'+ch for name,channels in weights.items() if name.endswith('_channels')
       for mesh in [name[:-9]] for ch in channels}
rig=api['_make_tree'](spec,plugs)
api['_verify_peaks'](spec,plugs)
g=maya.cmds
assert len([p for p in g.nodes if p.count('|')==2 and p.startswith(rig+'|Action_')])==14
# Verify the complete hierarchy against active source targets in every action interval.
for index,clip in enumerate(spec['clips'],1):
    action=rig+'|Action_{:02d}_{}'.format(index,clip['id'])
    expected_regions={action+'|'+region for region in clip['regions']}
    assert {n for n in g.nodes if n.startswith(action+'|') and n.count('|')==3}==expected_regions
    declared=set()
    for region,entries in clip['regions'].items():
        region_path=action+'|'+region
        expected_leaves=set()
        for mesh,ch,profile in entries:
            leaf=region_path+'|'+mesh+'__'+ch
            expected_leaves.add(leaf)
            declared.add((mesh,ch))
            assert g.values[leaf+'.MinWeight']==0 and g.values[leaf+'.MaxWeight']==1
        assert {n for n in g.nodes if n.startswith(region_path+'|')}==expected_leaves
    active={(mesh,ch) for mesh,rows in weights.items() if not mesh.endswith('_channels')
            for col,ch in enumerate(weights[mesh+'_channels'])
            if any(row[col] for row in rows[clip['start']-1:clip['end']])}
    assert declared==active,(clip['id'],declared^active)
max_error=max(abs(g.getAttr(plugs[mesh,ch],time=i)-v)
    for mesh,rows in weights.items() if not mesh.endswith('_channels')
    for i,row in enumerate(rows,1) for ch,v in zip(weights[mesh+'_channels'],row))
assert max_error<1e-6,max_error
anger=rig+'|Action_08_Fury'
brows=anger+'|Brows'
leaf=brows+'|Brow_L__Fury'
right=brows+'|Brow_R__Fury'
mouth=plugs['Body','Fury_Mouth']
left_target=plugs['Brow_L','Fury']
right_target=plugs['Brow_R','Fury']
frame=256
assert {p.split('|')[-1] for p in g.nodes if p.startswith(anger+'|') and p.count('|')==3}=={'Brows','Eyes','Mouth'}
assert {p.split('|')[-1] for p in g.nodes if p.startswith(brows+'|')}=={'Brow_L__Fury','Brow_R__Fury'}
assert g.getAttr(leaf+'.AppliedWeight',frame)==1
g.setAttr(leaf+'.MaxWeight',.65)
assert g.getAttr(left_target,frame)==.65 and g.getAttr(right_target,frame)==1
g.setAttr(brows+'.Strength',.2)
g.setAttr(leaf+'.MinWeight',.35)
assert g.getAttr(leaf+'.AppliedWeight',frame)==.35
assert g.getAttr(right+'.AppliedWeight',frame)==.2
assert g.getAttr(mouth,frame)==1
g.setAttr(leaf+'.MaxWeight',.1)
assert g.getAttr(left_target,frame)==.1
g.setAttr(anger+'.Strength',0)
assert g.getAttr(left_target,frame)==g.getAttr(mouth,frame)==0
assert g.getAttr(plugs['Brow_L','Grin'],15)==1

# The cry and half-blink use some of the same targets, with independent ranges.
shared=plugs['Body','Sob_Eyelids']
cry=rig+'|Action_02_Sob|Eyes|Body__Sob_Eyelids'
g.setAttr(cry+'.MinWeight',.25)
g.setAttr(cry+'.MaxWeight',.4)
assert g.getAttr(shared,33)==.25
assert g.getAttr(shared,47)==.4
assert g.getAttr(shared,69)==0
assert g.getAttr(shared,86)==.5
print('Graph:',len(g.nodes),'nodes,',len(plugs),'target connections; 453 frames, max error:',max_error)

