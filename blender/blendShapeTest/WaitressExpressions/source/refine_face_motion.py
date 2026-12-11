"""Refit the established targets without changing their channels or frame ranges."""
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene;s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
body=s.objects['body2']

def points(o,k):
    a=np.empty((len(k.data),3),'f4');k.data.foreach_get('co',a.ravel())
    m=np.array(o.matrix_world)
    return (a@m[:3,:3].T+m[:3,3])*1000

def write(o,k,p):
    m=np.linalg.inv(np.array(o.matrix_world))
    a=np.ascontiguousarray(p*.001@m[:3,:3].T+m[:3,3],dtype='f4')
    k.data.foreach_set('co',a.ravel())

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

keys=body.data.shape_keys.key_blocks
base=points(body,keys[0]);x,y,z=base.T;h=abs(x)
edge=np.array([e.vertices[:] for e in body.data.edges])
source,dest=np.concatenate((edge,edge[:,::-1])).T
length=np.linalg.norm(base[source]-base[dest],axis=1)
weights=1/np.maximum(length,.55)
total=np.bincount(source,weights,minlength=len(base))
def relax(delta,region,passes):
    result=delta.copy()
    for _ in range(passes):
        avg=np.column_stack([np.bincount(source,weights*result[dest,i],minlength=len(base))/np.maximum(total,1e-8) for i in range(3)])
        result+=region[:,None]*(avg-result)
    return result

# Relax the sharp transition from the moving corners to the stationary outer cheek.
# Upper and lower lip banks only exchange displacements along connected surface edges.
corner=smooth((h-9)/8)*smooth((44-h)/14)*smooth((z-713)/13)*smooth((773-z)/19)*smooth((10-y)/16)
skin=smooth((-y-16)/15)
def patch(cx,cz,wx,wz):
    return np.exp(-((h-cx)/wx)**2-((z-cz)/wz)**2)*skin

# Lift, width and forward roll are in millimetres in the imported character's world coordinates.
profiles={
 'Mouth and cheek | grin':(2.1,1.15,.65), 'Mouth and cheek | cry':(2.5,.85,1.05),
 'Single corner':(1.75,.55,.45),'Laugh':(3.0,1.75,.7),'Surprise':(1.95,.75,1.35),
 'Fury':(3.15,1.8,.85),'Smug':(1.65,.65,.4),'Wail':(2.85,1.25,.95),
 'Doubt':(.78,.45,.35),'Panic':(2.8,1.25,1.4),'Dizzy':(.6,.35,.25),'Wink':(1.8,1.0,.6)}
for name,(lift,flare,roll) in profiles.items():
    k=keys.get(name) or keys[name+'_Mouth']
    d=points(body,k)-base
    d=relax(d,corner*.82,22)
    if name in ('Panic','Surprise','Wail'):
        # Broaden the cheek support beneath the corner as the mandible descends.
        d[:,2]-=patch(23,738,15,10)*(2.4 if name=='Panic' else 1.55)
    asym=.25+.75*smooth(.5+x/19) if name in ('Single corner','Smug','Wink') else 1
    alar=patch(7.5,757.7,4.7,4.9)
    upper=patch(6,744.4,10.4,3.6)*smooth((z-739.3)/3.6)
    bridge=patch(3.2,750,6.8,5.5)
    cheek=patch(17,753,8.5,8)
    d[:,2]+=asym*lift*(.95*upper+.82*bridge+.69*alar+.48*cheek+.13*patch(0,760,5,5))
    d[:,0]+=asym*np.sign(x)*flare*(alar+.56*cheek+.19*upper)
    d[:,1]-=asym*roll*(.68*upper+.45*alar+.32*bridge+.15*cheek)
    write(body,k,base+d)

# A half-blink should compress the lower eyelid onto its cheek pad without dragging the nose.
for name in ('Lid sweep | cry','Laugh_Eyes','Wail_Eyes','Wink_Eyes'):
    k=keys[name];p=points(body,k)
    hemi=smooth(.5+x/12) if name=='Wink_Eyes' else 1
    pad=patch(28,767.6,10.5,5.4)*hemi
    p[:,2]+=.85*pad;p[:,1]-=.42*pad;write(body,k,p)

# Establish a binocular primary gaze by easing the source's inward convergence;
# preserve each sphere centre and length of its vertex radii in all authored poses.
aim={'Surprise':(0,.075),'Fury':(0,-.075),'Smug':(.115,.005),'Wail':(0,.012),
     'Doubt':(-.145,.02),'Panic':(.065,.085),'Wink':(-.115,.015)}
for o in [s.objects['eyeLeft'],s.objects['eyeRigh']]:
    eye_keys=o.data.shape_keys.key_blocks
    p=points(o,eye_keys[0]);center=(p.min(0)+p.max(0))/2
    sign=np.sign(center[0])
    for k in eye_keys:
        yaw,pitch=aim.get(k.name,(0,0))
        # The nose-side eye has less clearance when the lower and upper lids converge.
        if np.sign(yaw)==-sign:yaw*=.7
        rot=np.array(Matrix.Rotation(sign*.10+yaw,3,'Z')@Matrix.Rotation(-pitch,3,'X'))
        q=center+(p-center)@rot.T
        write(o,k,q)
        if k==eye_keys[0]:
            m=np.linalg.inv(np.array(o.matrix_world))
            o.data.vertices.foreach_set('co',np.ascontiguousarray(q*.001@m[:3,:3].T+m[:3,3],dtype='f4').ravel())
# Tear ribbons follow the revised cheek surface with the original edge offsets.
polys=[list(f.vertices) for f in body.data.polygons]
for f in [40,43,47,58,62,65]:
    s.frame_set(f);bpy.context.view_layer.update()
    ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    tree=BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],polys)
    for o in [s.objects['Cheek tear -1'],s.objects['Cheek tear 1']]:
        k=o.data.shape_keys.key_blocks['Tear | '+str(f)];p=points(o,k)
        for i,(xx,yy,zz) in enumerate(p):
            hit=tree.ray_cast((xx*.001,-.12,zz*.001),(0,1,0))[0]
            if hit is not None:p[i,1]=hit.y*1000-.65-1.15*(1-(i%9/4-1)**2)
        write(o,k,p)
s.frame_set(1);s.render.engine='CYCLES'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Waitress_Cycles.blend'))
s.render.engine='BLENDER_EEVEE_NEXT'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Waitress_EEVEE.blend'))
