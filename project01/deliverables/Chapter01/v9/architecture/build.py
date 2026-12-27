"""Run headless with Blender 5.2, --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P build.py"""
from pathlib import Path
import bpy, json, random, shutil, math
from mathutils import Vector as V
from math import sin,cos,tau
P=Path(__file__).resolve().parent
C=P.parents[1]
N='W9_Palisade'
pos=V((23,24,0))
Z=V((0,0,1)); Y=V((0,1,0)); X=V((1,0,0))
rng=random.Random(9017)
u=rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene
sc.name='idle1'; sc.render.fps=24; sc.frame_end=193
with bpy.data.libraries.load(str(C/'v3/Chapter01-V3.blend')) as (src,dst):
    dst.objects=['断垣与木栅']
source,=dst.objects
mesh=source.data
assert mesh.name=='C1_Stockade' and len(mesh.polygons)==3820
original=[v.co+source.location for v in mesh.vertices]
fires={r['name']:V((x,-y,z-.035)) for r in json.loads((C/'v8/fires.json').read_bytes()) for x,z,y in [r['pos']] if r['name'] in ['C8_Logs','C8_Breach','C8_Timber','C8_East']}
def dist(p):
    return min(math.hypot(p.x-f.x,p.y-f.y) for f in fires.values())
# Rectangles in the unmodified 1536 x 1024 atlas, measured from upper left.
# Timber runs toward +U in the planed region, toward -V in the bark region.
tiles={
 'bark':(14,14,497,498),'cut':(529,14,1008,499),
 'split':(741,144,990,334),'sap':(556,224,777,371),
 'stone':(15,530,498,1006),'lichen':(539,542,985,983),
 'iron':(1114,77,1173,152),'edge':(1137,116,1160,153),
 'rivet':(1141,141,1156,155),'hemp':(1048,547,1323,736),
 'tar':(1167,81,1181,147),'coal':(1105,167,1169,183),
 'scorch':(23,212,39,267),'rust':(799,279,838,305)
}
def sample(t,a,b):
    l,h,r,d=tiles[t]
    return ((l+(r-l)*a)/1536,1-(d+(h-d)*b)/1024)
verts=[]; faces=[]; uv=[]
def points(seq):
    i=len(verts);verts.extend(seq);return list(range(i,len(verts)))
def face(ids,t,coords=None):
    faces.append(ids)
    if coords is None:
        n=len(ids);coords=[(.5+.44*cos(tau*j/n+.7854),.5+.44*sin(tau*j/n+.7854)) for j in range(n)]
    assert len(ids)==len(coords)
    uv.extend(sample(t,a,b) for a,b in coords)
def quad(ids,t,a,b,c,d,turn=False):
    q=[(a,c),(b,c),(b,d),(a,d)]
    face(ids,t,[(y,x) for x,y in q] if turn else q)
def center(q):return sum(q,V())/len(q)
def ring(a,b,r,s,t,n=5):
    axis=(b-a).normalized();i=axis.orthogonal().normalized();j=axis.cross(i)
    ds=[i*cos(k*tau/n)+j*sin(k*tau/n) for k in range(n)]
    bot=points([a+r*v for v in ds]);top=points([b+s*v for v in ds])
    face(bot[::-1],t);face(top,t)
    for k in range(n):
        h=(k+1)%n
        quad([bot[k],bot[h],top[h],top[k]],t,k/n,(k+1)/n,0,1,t!='bark')
def shard(p,axis,r,t,inner):
    v=axis.normalized();a=v.orthogonal().normalized();b=v.cross(a)
    dirs=[a*cos(k*tau/3)+b*sin(k*tau/3) for k in range(3)]
    ids=points([p+r*v for v in dirs]+[p+axis])
    face(ids[:3][::-1],t)
    for k in range(3):
        face([ids[k],ids[(k+1)%3],ids[3]],inner if k==1 else t,[(0,.08),(0,.9),(1,.57)])
# Source order from v2/camp.py. Use the actual indexed faces and positions.
cursor=0
def read(n,nv):
    global cursor
    fs=[list(mesh.polygons[j].vertices) for j in range(cursor,cursor+n)]
    cursor+=n
    i=min(min(f) for f in fs)
    assert max(max(f) for f in fs)==i+nv-1
    return original[i:i+nv],[[v-i for v in f] for f in fs]
def block(kind,hot=False):
    vs,fs=read(6,8);ids=points(vs)
    for k,f in enumerate(fs):
        t=kind
        if kind=='stone' and k==5 and rng.random()<.38:t='lichen'
        if hot and k in (1,5):t='tar' if kind=='stone' else 'coal'
        a=u(0,.4);b=u(0,.63)
        w=u(.38,.58)
        if kind=='stone' and 1<=k<=4:
            quad([ids[j] for j in f],t,a,a+w*.83,.03,.98)
        else:
            quad([ids[j] for j in f],t,a,a+w,b,b+.29)
    return center(vs)
def rod(kind,damage=0):
    vs,fs=read(7,10)
    a,b=center(vs[:5]),center(vs[5:])
    d=(b-a).normalized()
    if damage:
        for k in range(5):
            vs[k+5]=a+(b-a)*(damage+u(-.075,.11))+(vs[k]-a)*u(.51,.88)
        b=center(vs[5:])
    ids=points(vs)
    p=u(0,.36);w=u(.39,.63);q=u(0,.12)
    for k,f in enumerate(fs):
        ff=[ids[j] for j in f]
        if k<2:
            face(ff,('coal' if kind in ('coal','tar') else 'split') if k==1 else kind)
        else:
            t=kind
            if kind=='coal' and rng.random()<.29:t='tar'
            if kind=='split' and rng.random()<.4:t='sap'
            if kind=='split':
                quad(ff,t,p,p+w,q,.99,True)
            elif kind=='coal':
                quad(ff,t,.02,.98,.02,.98,t=='coal')
            else:
                quad(ff,t,p+w*(k-2)/5,p+w*(k-1)/5,q,.99,t in ('cut','sap','split'))
    # Peeling slivers of bark on the charred logs. Each is a shallow closed wedge.
    if kind=='coal' and not damage:
        for k in range(5):
            h=(k+1)%5
            mid=(vs[k]+vs[h])*.5
            n=(mid-a).normalized()
            edge=vs[h]-vs[k]
            for j in range(2):
                p=mid+edge*(.45*j-.23)
                q=p+(b-a)*(.02+.15*((k+j)%3))
                end=p+(b-a)*(.95-.13*((2*k+j)%3))
                wedge=points([q-edge*.18-n*.007,q+edge*.18-n*.007,
                              q.lerp(end,.37)+n*.034,end+n*.009])
                for faceids,tex in [((0,1,2),'tar'),((0,2,3),'scorch'),
                                    ((2,1,3),'bark' if j else 'tar'),((1,0,3),'coal')]:
                    face([wedge[i] for i in faceids],tex,[(.04,.03),(.98,.21),(.57,.99)])
    if damage:
        for k in range(5):
            v=vs[5+k]-b
            shard(b+v*.71-Z*.09,Z*u(.21,.55)+v*u(.3,.86),u(.043,.086),kind,'split' if k%3==0 else 'scorch')
    return a,b,[v-a for v in vs[:5]]
# Profile follows the exact pentagonal cross-section, including the lean of each post.
def collar(c,axis,dirs,rope=False,burn=False):
    if rope:
        profile=[(-.10,.996),(-.074,1.175),(-.019,1.17),(.003,1.052),(.035,1.172),(.092,1.15),(.112,.995)]
        mats=['rust','hemp','rust','rust','hemp','sap']
    else:
        profile=[(-.113,.993),(-.086,1.13),(.086,1.13),(.113,.993)]
        mats=['tar','iron','edge']
    skew=u(-.054,.054)
    prev=None
    for i,(h,s) in enumerate(profile):
        row=points([c+v*s+axis*(h+skew*v.x*4) for v in dirs])
        if prev:
            for k in range(5):
                j=(k+1)%5
                quad([prev[k],prev[j],row[j],row[k]],mats[i-1],0,1,.08,.92)
        else:face(row[::-1],'tar')
        prev=row
    face(row,'tar')
    front=min([(dirs[k]+dirs[k-1])*.5 for k in range(5)],key=lambda v:v.y)
    v=front.normalized();pt=c+front*1.105+axis*(skew*front.x*4)
    if not rope:
        ring(pt-v*.012,pt+v*.046,.069,.046,'rivet' if not burn else 'rust',5)
    else:
        across=axis.cross(v)
        ring(pt-axis*.1-across*.056,pt+axis*.106+across*.056,.052,.051,'sap',4)
        ring(pt+axis*.04,pt-axis*u(.25,.42)+v*.065-across*.13,.046,.021,'hemp',4)
for i in range(54):
    vs,fs=read(20,12);ids=points(vs);c=center(vs)
    t='lichen' if i%3==2 and rng.random()<.47 else 'stone'
    for f in fs:
        p,q,r=[vs[k] for k in f];n=(q-p).cross(r-p)
        ax=max(range(3),key=lambda j:abs(n[j]))
        face([ids[j] for j in f],t,[(.5+(vs[j]-c)[(ax+1)%3]*.48,.5+(vs[j]-c)[(ax+2)%3]*.49) for j in f])
damage_count=0
for x in range(8,61):
    if 16<=x<=22:continue
    wall=block('stone')
    for j in range(2):
        v=original[mesh.polygons[cursor].vertices[0]]
        hot=dist(v)<1.58
        broken=hot or (x,j) in [(15,1),(23,0),(24,0),(26,0),(41,1),(44,0),(10,0),(32,1),(51,1),(58,0)]
        a,b,dirs=rod('coal' if hot else ('cut' if rng.random()<.19 else 'bark'))
        axis=(b-a).normalized()
        rod(('coal' if hot else 'cut') if broken else 'split',u(.14,.31) if broken else 0)
        damage_count+=int(broken)
        if not broken or j==0:
            collar(b-axis*u(.26,.59),axis,dirs,False,hot)
        if not hot and (x+2*j)%3==0:
            collar(b-axis*min(1.19,(b-a).length-.4),axis,dirs,True)
        if broken:
            for _ in range(3):
                v=rng.choice(dirs)
                shard(b+v*.85-axis*u(.29,.55),axis*u(.37,.77)+v*.64,.073,'scorch' if hot else 'cut','sap')
    if x%3==0:
        for i in range(3):
            pt=block('iron')
            if i!=1:ring(pt-Y*.073,pt-Y*.143,.075,.051,'rivet',5)
    for h in range(2):
        pt=block('cut',dist(wall-Y)<1.8)
        if h==0:
            ring(pt-Y*.13-Z*.042,pt+Y*.66-Z*.24,.112,.143,'cut',4)
    if x%3==0 and dist(wall-Y)>1.6:
        # Cross-lash the existing rails at the junction with the iron cleat.
        for sign in (-1,1):
            mid=pt-Y*.218-Z*.305
            v=Z*.382+X*.281*sign
            ring(mid-v,mid+v,.048,.047,'hemp',5)
            for end in (-1,1):
                q=mid+v*end
                ring(q,q+Y*.24,.046,.043,'sap',4)
for j in range(48):
    v=original[mesh.polygons[cursor].vertices[0]]
    heat=dist(v)<1.7
    a,b,dirs=rod('coal' if heat else rng.choice(['bark','cut','bark']))
    axis=(b-a).normalized()
    if dist(b)<1.75 or heat:
        for k in range(5):
            v=dirs[k]
            shard(b+v*.72-axis*.075,axis*u(.165,.47)+v*u(.23,.73),u(.042,.078),'coal' if k%2 else 'scorch','sap' if k%3==1 else 'tar')
        for k in range(3):
            v=dirs[k]
            shard(a.lerp(b,u(.2,.68))+v*.85,axis*u(.24,.72)+v*.56,.054,'tar','scorch')
    elif j%4==0:
        collar(b-axis*.21,axis,dirs,True)
assert cursor==len(mesh.polygons)
tri=sum(len(f)-2 for f in faces)
print('Geometry',tri,len(uv),damage_count,flush=True)
assert tri<20000 and max(len(uv),tri*3)<65535
me=bpy.data.meshes.new(N);me.from_pydata([v-pos for v in verts],[],faces)
me.uv_layers.new(name='UVMap').data.foreach_set('uv',[x for p in uv for x in p])
me.update()
assert not me.validate() and all(0<x<1 for p in uv for x in p)
o=bpy.data.objects.new(N,me);sc.collection.objects.link(o)
bpy.context.view_layer.objects.active=o;o.select_set(True)
tex='AutumnAtlas.png'
shutil.copyfile(C/'v3/assets'/tex,P/tex)
mat=bpy.data.materials.new(N+'_Mat');mat.use_nodes=True;me.materials.append(mat)
tr=mat.node_tree;node=tr.nodes.new('ShaderNodeTexImage')
image=node.image=bpy.data.images.load(str(P/tex));node.location=(-560,230)
assert tuple(image.size)==(1536,1024)
bs=tr.nodes['Principled BSDF'];tr.links.new(node.outputs['Color'],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=.82
sc.frame_set(1);bpy.context.view_layer.update()
assert bpy.ops.export_scene.fbx(filepath=str(P/(N+'.fbx')),use_selection=True,object_types={'MESH','ARMATURE'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,use_armature_deform_only=True,bake_anim=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_step=1,bake_anim_simplify_factor=0.0,use_triangles=True,path_mode='STRIP',mesh_smooth_type='FACE')=={'FINISHED'}
o.location=pos;image.pack();image.filepath='//'+tex
bpy.data.objects.remove(source,do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(P/(N+'.blend')),compress=True)
(P/'layout.json').write_text(json.dumps({N:dict(pos_m=[23.,.035,-24.],material=1,texture=tex,bones=0,triangles=tri)},indent=2))
