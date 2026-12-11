import json,sys,types,runpy,bisect
from pathlib import Path
root=Path('blendShapeTest/WaitressExpressions')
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
        if typ=='clamp' and at=='outputR':return min(get(n+'.maxR'),max(0,get(n+'.inputR')))
        if typ=='plusMinusAverage' and at=='output1D':
            return sum(get(k) for k in self.inputs if k.startswith(n+'.input1D['))
        return self.values.get(p,0)
maya.cmds=Graph();maya.mel=types.ModuleType('mel')
api=runpy.run_path(str(root/'Maya/ActionRig/install_action_rig.py'))
spec=json.loads((root/'Maya/ActionRig/action_controls.json').read_text(encoding='utf8'))
weights=json.loads((root/'checks/maya_action_weights.json').read_text())
plugs={(mesh,ch):mesh+'.'+ch for name,channels in weights.items() if name.endswith('_channels')
       for mesh in [name[:-9]] for ch in channels}
rig=api['_make_tree'](spec,plugs)
api['_verify_peaks'](spec,plugs)
g=maya.cmds
assert len([p for p in g.nodes if p.count('|')==2 and p.startswith(rig+'|Action_')])==14
max_error=max(abs(g.getAttr(plugs[mesh,ch],time=i)-v)
    for mesh,rows in weights.items() if not mesh.endswith('_channels')
    for i,row in enumerate(rows,1) for ch,v in zip(weights[mesh+'_channels'],row))
assert max_error<1e-6,max_error
mouth=rig+'|Action_01_Grin|Mouth'
t=15
upper=plugs['Body','Grin_MouthCheek__UpperLip']
other=plugs['Body','Grin_MouthCheek__LowerLipChin']
nose=plugs['Body','Grin_MouthCheek__NosePhiltrum']
baseline=g.getAttr(upper,t);nose_base=g.getAttr(nose,t)
g.setAttr(mouth+'|UpperLip.MaxWeight',.3)
assert abs(g.getAttr(upper,t)-.3)<1e-7 and g.getAttr(other,t)>.9
g.setAttr(mouth+'.Strength',.2)
assert abs(g.getAttr(upper,t)-baseline*.2)<1e-7 and g.getAttr(nose,t)==nose_base
g.setAttr(rig+'|Action_01_Grin.Strength',0)
assert g.getAttr(upper,t)==g.getAttr(nose,t)==0 and g.getAttr(plugs['Body','Sob_MouthCheek__UpperLip'],47)>.9
print('Graph model:',len(g.nodes),'nodes;',len(plugs),'target connections; default maximum error:',max_error)
