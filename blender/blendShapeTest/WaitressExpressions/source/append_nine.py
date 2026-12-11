"""Append the nine facial performances to the reviewed five-action checkpoint."""
import json, math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
body=s.objects['body2']
def block(o,name): return o.data.shape_keys.key_blocks[name]
def points(o,name=None):
    source=block(o,name).data if name else o.data.vertices
    a=np.empty((len(source),3),'f4')
    source.foreach_get('co',a.ravel())
    m=np.array(o.matrix_world)
    return (a@m[:3,:3].T+m[:3,3])*1000
def target(o,name,world):
    if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    k=o.shape_key_add(name=name,from_mix=False)
    m=np.linalg.inv(np.array(o.matrix_world))
    a=(world*.001)@m[:3,:3].T+m[:3,3]
    k.data.foreach_set('co',np.ascontiguousarray(a,dtype='f4').ravel())
    return k
def weight(k,f,v):
    k.value=float(v);k.keyframe_insert(data_path='value',frame=f)
def pose(k,start,curve):
    weight(k,start,0)
    for t,v in curve:weight(k,start+t,v)
    weight(k,start+29,0)
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
P=points(body);x,y,z=P.T;side=smooth(.5+x/18)
G=points(body,'Mouth and cheek | grin')-P;C=points(body,'Mouth and cheek | cry')-P
L=points(body,'Lid sweep | cry')-P
# Match the diagnostic clips already present in the web preview and Maya file.
single=target(body,'Single corner',P+G*side[:,None])
for index,controls in enumerate([
    [block(body,'Lid sweep | cry')]+[block(o,'02 | Sob') for o in s.objects if o.name.startswith('eyelish')],
    [block(body,'Mouth and cheek | cry'),block(s.objects['Lower dental arch'],'02 | Sob')],[single]]):
    for k in controls:
        for t,level in enumerate([*range(9),8,8,*range(7,-1,-1)]):
            v=smooth(level/8)*(.5 if index<2 else 1)
            for sub in (0,1):weight(k,70+index*38+2*t+sub,v)
    s.timeline_markers.new(['Half blink','Half jaw','Single corner'][index],frame=70+index*38)
# Different attack, sustain and recoil timing for each expression.
names=['闭眼大笑','瞪眼吃惊','咬牙发火','挑眉得意','嚎啕大哭','侧目怀疑','惊恐尖叫','晕头转向','眨眼吐舌']
ids=['Laugh','Surprise','Fury','Smug','Wail','Doubt','Panic','Dizzy','Wink']
curves=[
 [(4,.28),(9,.87),(12,1),(16,.78),(20,.98),(24,.72)],
 [(3,.07),(7,.96),(10,1),(17,.94),(22,.78)],
 [(4,.27),(9,.93),(12,1),(17,.87),(21,.98),(24,.79)],
 [(5,.16),(10,.71),(14,1),(20,.98),(24,.75)],
 [(4,.24),(9,.85),(12,1),(16,.71),(20,1),(23,.89)],
 [(4,.18),(10,.81),(13,1),(21,.98),(25,.71)],
 [(3,.24),(6,.96),(9,1),(13,.83),(16,1),(21,.94),(24,.77)],
 [(4,.23),(8,.8),(12,1),(16,.93),(21,1),(25,.7)],
 [(4,.20),(8,.83),(12,1),(19,.99),(23,.8)]]
# Mouth region inferred from the previously reviewed targets on this topology.
near=np.exp(-((z-740)/10.5)**2-(np.abs(x)/24)**4)*smooth((4-y)/17)
corner=np.clip(abs(x)/17,0,1)
mouthmask=np.exp(-(np.maximum(abs(x)-13,0)/12)**2-((z-739)/11)**2)*smooth((5-y)/17)
# (grin, sob) select lip and chin motion; the corrective changes width, slope, and puckering.
mix=[(.94,.67),(-.30,1.36),(.48,.16),(.8,0),(.24,1.42),(.06,.11),(.15,1.68),(.04,.10),(.76,.36)]
lids=[(1,1),(-.18,-.18),(.30,.27),(.45,.67),(1,1),(.45,.67),(-.23,-.22),(-.05,-.05),(.01,1)]
brows=[(.43,.43),(.79,.79),(-1.55,-1.55),(-.77,.76),(1.06,1.06),(-.83,-.40),(.99,.99),(.67,.55),(.54,-.75)]
eye_turn=[(0,0),(0,.10),(0,-.13),(.22,.01),(0,.02),(-.31,.05),(.12,.14),(0,0),(-.22,.03)]
jaw=[-8.8,-12,0,-.6,-12,0,-13,-.4,-4]
lid_objs=[o for o in s.objects if o.name.startswith('eyelish')]
brow_objs=[o for o in s.objects if o.name.startswith('eyelibrow')]
eyes=[s.objects[k] for k in ('eyeLeft','eyeRigh')]
lower=s.objects['Lower dental arch']
entries=[]
for i,(slug,label) in enumerate(zip(ids,names)):
    start=184+30*i;curve=curves[i]
    entries.append(dict(name=label,id=slug,start=start,end=start+29,peak=start+max(curve,key=lambda p:p[1])[0]))
    s.timeline_markers.new(label,frame=start)
    g,c=mix[i]
    d=g*G+c*C
    if slug=='Laugh':
        d[:,2]+=near*(3.7*corner**2-1.2)
    if slug in ('Surprise','Panic'):
        d[:,0]-=np.sign(x)*near*corner*(8.5 if i==1 else .2)
        d[:,2]+=near*corner**2*(5.2 if i==1 else -2.7)
    if slug=='Fury':
        d[:,2]+=near*(-9.5*corner**2+1.3*np.tanh(x/7))
        d[:,0]+=near*np.sign(x)*4.0
    if slug=='Smug':
        d*= (.18+.94*side[:,None])
        d[:,2]+=near*side*2.3
    if slug=='Doubt':
        d[:,0]+=near*2.0
        d[:,2]+=near*(-3.8*np.tanh(x/11)-1.6*corner)
    if slug=='Dizzy':
        d[:,2]+=mouthmask*(2.5*np.sin(x/3.3)-1.3*corner)
    if slug=='Wink':d[:,2]+=near*(5*side*corner**2)
    eyelid=lids[i][0]+(lids[i][1]-lids[i][0])*side
    # Eye opening moves out along the globe; limit depth to avoid eyelid inversion.
    lid_delta=L*eyelid[:,None]
    if min(lids[i])<0: lid_delta[:,1]*=.32
    pose(target(body,slug+'_Mouth',P+d),start,curve)
    pose(target(body,slug+'_Eyes',P+lid_delta),start,curve)
    for o in lid_objs:
        p=points(o);sg=int(p[:,0].mean()>0)
        dl=(points(o,'02 | Sob')-p)*lids[i][sg]
        if lids[i][sg]<0:dl[:,1]*=.32
        pose(target(o,slug,p+dl),start,curve)
    for o in brow_objs:
        p=points(o);sg=int(p[:,0].mean()>0)
        v=brows[i][sg]
        b=(points(o,'02 | Sob' if v>=0 else '01 | Grin')-p)*abs(v)
        if slug in ('Surprise','Panic','Laugh'):b[:,2]+=3.4 if i==1 else 1.8
        if slug=='Fury':b[:,0]-=np.sign(p[:,0])*1.6
        b[:,1]-=.9
        pose(target(o,slug,p+b),start,curve)
    for o in eyes:
        a,h=eye_turn[i]
        if a==h==0:continue
        p=points(o);center=(p.min(0)+p.max(0))/2
        rot=np.array(Matrix.Rotation(a,3,'Z')@Matrix.Rotation(-h,3,'X'))
        pose(target(o,slug,center+(p-center)@rot.T),start,curve)
    if jaw[i]:
        p=points(lower);delta=np.array([0,-jaw[i]*.12,jaw[i]])
        pose(target(lower,slug,p+delta),start,curve)

def mat(name,c):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=.45
    return m
# Rounded tongue bends down over the lower lip. The same volume sits behind the teeth in open-mouth poses.
bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24)
tongue=bpy.context.object;tongue.name='Tongue'
unit=np.array([v.co[:] for v in tongue.data.vertices]);u,v,w=unit.T
tongue.data.materials.append(mat('Tongue rose',(.68,.14,.19)))
for f in tongue.data.polygons:f.use_smooth=True
rest=np.column_stack((u*5,-12+v*4,738+w*1.8))
for vt,co in zip(tongue.data.vertices,rest):vt.co=co*.001
for i in [0,1,4,6,8]:
    if i==8:
        tip=(1-v)/2
        dest=np.column_stack((u*8.5-4.1*tip,-35+v*11.8,739.0-12.8*tip**1.8+2.4*w-.75*np.exp(-(u/.14)**2)*tip))
    else:
        dest=np.column_stack((u*11,-26+v*6,739+jaw[i]+w*2.6))
    pose(target(tongue,ids[i],dest),entries[i]['start'],curves[i])
# Shift the original tears' facial animation onto the new wail with its own release.
for o in [ob for ob in s.objects if ob.name.startswith('Cheek tear')]:
    start=entries[4]['start']
    tear_keys=list(o.data.shape_keys.key_blocks)[1:]
    for k in tear_keys:
        for t,orig in [(0,39),(4,40),(8,43),(12,47),(20,58),(24,62),(27,65),(29,66)]:
            s.frame_set(orig);value=k.value
            weight(k,start+t,value)
    for f,hidden in [(start,True),(start+4,False),(start+28,True)]:
        for prop in ['hide_viewport','hide_render']:
            setattr(o,prop,hidden);o.keyframe_insert(data_path=prop,frame=f)
# Spirals wrap the character's own spherical eyes. The cover rises from inside the eye
# and retracts during release. The spiral graphic uses head-space projected UVs.
size=384
gy,gx=np.mgrid[0:size,0:size];X=(gx+.5)/size*2-1;Z=(gy+.5)/size*2-1
r=np.hypot(X,Z);ang=np.arctan2(Z,X)
phase=(r*22-ang+math.pi)%(2*math.pi)-math.pi
stroke=(1-smooth((abs(phase)*np.maximum(r,.045)/(1+22*r)-.028)/.012))*smooth((.74-r)/.08)
color=np.array([.96,.92,.84])[None,None,:]*(1-stroke[:,:,None])+np.array([.065,.019,.014])[None,None,:]*stroke[:,:,None]
im=bpy.data.images.new('DizzySpirals',width=size,height=size,alpha=True)
im.pixels.foreach_set(np.ascontiguousarray(np.dstack((color,np.ones_like(r))),dtype='f4').ravel());im.pack()
ink=mat('Spiral eye print',(1,1,1))
tex=ink.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im
ink.node_tree.links.new(tex.outputs['Color'],ink.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
for eye in eyes:
    p=points(eye);center=(p.min(0)+p.max(0))/2
    me=eye.data.copy()
    o=bpy.data.objects.new('Spiral_'+eye.name,me);s.collection.objects.link(o)
    if me.shape_keys:o.shape_key_clear()
    me.materials.clear();me.materials.append(ink)
    unit=p-center
    for vert,co in zip(me.vertices,center+unit*.83):vert.co=co*.001
    uv=me.uv_layers.active
    # Centre the illustration inside each visible eye opening.
    cx=28*np.sign(center[0]);cz=786
    for lp in me.loops:
        pos=p[lp.vertex_index];uv.data[lp.index].uv=(.5+(pos[0]-cx)/33,.5+(pos[2]-cz)/33)
    for vt in me.polygons:vt.use_smooth=True
    peak=center+unit*1.015
    k=target(o,'SpiralReveal',peak)
    pose(k,entries[7]['start'],[(3,0),(6,1),(23,1),(26,0)])
    # Alternate spiral orientation during the hold by rotating the spherical overlay around its viewing axis.
    pivot=np.array([cx,center[1],cz])
    rot=np.array(Matrix.Rotation(.50,3,'Y'))
    turn=target(o,'Swirl',center+unit*.83+(peak-pivot)@rot.T+pivot-peak)
    pose(turn,entries[7]['start'],[(6,0),(11,.85),(17,.12),(22,1),(25,0)])
    st=entries[7]['start']
    for f,hidden in [(1,True),(st+5,False),(st+25,True)]:
        for prop in ['hide_viewport','hide_render']:
            setattr(o,prop,hidden);o.keyframe_insert(data_path=prop,frame=f)
s.frame_end=entries[-1]['end']
s.frame_set(1);s.camera=s.objects['Portrait - front']
(root/'source'/'nine_clips.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
s.render.engine='CYCLES'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Waitress_Cycles.blend'))
s.render.engine='BLENDER_EEVEE_NEXT'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Waitress_EEVEE.blend'))

