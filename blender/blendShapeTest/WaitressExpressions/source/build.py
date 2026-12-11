from pathlib import Path
import math, sys, heapq
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'source'))
from studio import configure,camera,light
S=bpy.context.scene
for o in S.objects:
    if o.hide_get(): o.hide_render=True
bpy.context.preferences.filepaths.save_version=0
body=S.objects['body2']
def coords(o):
    m=np.array(o.matrix_world)
    return (np.array([v.co[:] for v in o.data.vertices])@m[:3,:3].T+m[:3,3])*1000
def key(o,name,points):
    if not o.data.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
    k=o.shape_key_add(name=name,from_mix=False)
    m=np.linalg.inv(np.array(o.matrix_world))
    k.data.foreach_set('co',np.ascontiguousarray(points*.001@m[:3,:3].T+m[:3,3],dtype=np.float32).ravel())
    return k
def curve(a,frames):
    for f,v in frames:
        a.value=v
        a.keyframe_insert(data_path='value',frame=f)
grin=[(1,0),(6,.10),(15,1),(23,.95),(33,0),(66,0)]
cry=[(1,0),(32,0),(39,.28),(47,1),(54,.94),(58,1),(69,0)]
def keypair(o,p,g,c):
    curve(key(o,'01 | Grin',p+g),grin)
    curve(key(o,'02 | Sob',p+c),cry)
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
def eye_delta(p,mode,lash=False):
    x,y,z=p.T; h=np.abs(x); s=np.sign(x)
    xx=[11,14,16,19,23,27,31,35,39,43,46,49,55]
    top=np.interp(h,xx,[777,778,784,790,795,797.4,798.1,797.6,796.1,793,790,790,792])
    bot=np.interp(h,xx,[777,776,775,774,773.6,773.6,774,775,777,780,788.5,790,792])
    # Closing seam rises towards the temple and arcs over the cheek.
    t=np.clip((h-14)/33,0,1)
    seam=bot+.27*(top-bot)+1.3*np.sin(t*np.pi)
    if mode=='grin':
        dt=-.24*(top-bot)-2.4*(1-t)
        db=.13*(top-bot)
    else:
        dt=seam-top-1.35; db=seam-bot+1.7
    high=z>(top+bot)/2
    # Smooth falloff outward from the margins, maintaining the thickness of the lash strip.
    upper=np.exp(-(np.maximum(z-top-2,0)/8.5)**2)
    lower=np.exp(-(np.maximum(bot-z-1,0)/8.0)**2)
    w=np.where(high,upper,lower)*smooth((h-8)/6)*smooth((59-h)/9)*smooth((14-y)/14)*smooth((z-753)/10)*smooth((829-z)/10)
    dz=np.where(high,dt,db)*w
    if lash:
        dz=dt*np.exp(-(np.maximum(z-top-3,0)/17)**2)*smooth((59-h)/8)
    # Follow the front surface of the globe while the lids travel across the cornea.
    rz=z-786.23
    dy=-(np.sqrt(np.maximum(24**2-(rz+dz)**2,9))-np.sqrt(np.maximum(24**2-rz**2,9)))
    dy=np.clip(dy,-7,5)
    return np.column_stack((x*0,dy,dz))
p=coords(body)
adj=[set() for _ in p]; wedge=[{} for _ in p]
for e in body.data.edges:
    a,b=e.vertices; adj[a].add(b); adj[b].add(a)
for f in body.data.polygons:
    vs=list(f.vertices)
    for j,v in enumerate(vs):
        a,b=vs[j-1],vs[(j+1)%len(vs)]
        wedge[v].setdefault(a,set()).add(b)
        wedge[v].setdefault(b,set()).add(a)
def lip_seeds(ids):
    found=set()
    for seed in ids:
        found.add(seed)
        for j in adj[seed]:
            if abs(p[j,0])<.2: continue
            prev,cur=seed,j
            while abs(p[cur,0])<15.8 and abs(p[prev,0])<abs(p[cur,0]):
                found.add(cur)
                opts=adj[cur]-wedge[cur].get(prev,set())-{prev}
                if len(opts)!=1: break
                prev,cur=cur,opts.pop()
    return found
def dist(seeds):
    d=np.full(len(p),999.); queue=[(0.,v) for v in seeds];heapq.heapify(queue)
    for _,v in queue:d[v]=0
    while queue:
        w,i=heapq.heappop(queue)
        if w!=d[i] or w>40:continue
        for j in adj[i]:
            v=w+np.linalg.norm(p[j]-p[i])
            if v<d[j]: d[j]=v;heapq.heappush(queue,(v,j))
    return d
du=dist(lip_seeds([7504,7501,10563,2572,7513,11130,11131,15131,14894]))
dl=dist(lip_seeds([7514,12527,12526,7515,11244,11243,7516,14869,14868]))
def mouth(mode):
    x,y,z=p.T; h=abs(x)
    corner=np.clip(h/16.5,0,1)
    local=np.exp(-(np.maximum(np.minimum(du,dl)-1,0)/11.5)**2)
    upper=smooth(.5+(dl-du)/5)
    if mode=='grin':
        dz=upper*(3.0+6.9*corner**2)+(1-upper)*(-4.4+14.7*corner**2)
        widen=11.3; jaw=-1.7
    else:
        dz=upper*(5.5-13.5*corner**2)+(1-upper)*(-10.5+2.8*corner**2)
        widen=7.7; jaw=-7
    jawweight=np.exp(-((z-723)/12)**2)*np.exp(-(h/31)**4)*smooth((8-y)/18)
    cheek=np.exp(-((h-30)/12)**2-((z-758)/13)**2)*smooth((6-y)/13)
    return np.column_stack((np.sign(x)*widen*corner*local+np.sign(x)*cheek*1.4,
        -cheek*1.7+jawweight*(-jaw)*.20,
        local*(dz+(0.95*np.tanh(x/9)*corner if mode=="grin" else 0))+(1-local)*jawweight*jaw+cheek*(2.7 if mode=='grin' else 1.6)))
for mode,track in [('grin',grin),('cry',cry)]:
    for prefix,delta in [('Mouth and cheek',mouth(mode)),('Lid sweep',eye_delta(p,mode))]:
        curve(key(body,prefix+' | '+mode,p+delta),track)
faces_body=[list(f.vertices) for f in body.data.polygons]
def tree_for(points):
    return BVHTree.FromPolygons([Vector(v*.001) for v in points],faces_body)
skin0=tree_for(p)
def depth(tree,x,z):
    hit=tree.ray_cast(Vector((x*.001,-.12,z*.001)),Vector((0,1,0)))[0]
    return hit.y*1000 if hit else None
for o in list(S.objects):
    if o.name.startswith('eyelish'):
        v=coords(o); keypair(o,v,eye_delta(v,'grin',True),eye_delta(v,'cry',True))
    if o.name.startswith('eyelibrow'):
        v=coords(o); x,y,z=v.T; t=np.clip((abs(x)-11)/35,0,1)
        def brow(inner,outer,mode):
            dz=inner*(1-t)**1.5+outer*t**1.3
            dx=-np.sign(x)*(1-t)*1.8
            posed=tree_for(p+eye_delta(p,mode)+mouth(mode))
            # Move each transverse slice as one solid piece. Independent depth
            # projections on the front and back vertices can collapse a thin brow.
            stations=np.array([11.5,15,19,24,28.3,33,37,41.5,45.5])
            section=np.argmin(abs(abs(x[:,None])-stations),axis=1)
            offsets=[]
            for index in range(len(stations)):
                rows=np.flatnonzero(section==index)
                clearance=[depth(posed,x[i]+dx[i],z[i]+dz[i])-y[i] for i in rows]
                offsets.append(min(clearance)-.65)
            dy=np.interp(abs(x),stations,offsets)
            return np.column_stack((dx,dy,dz))
        keypair(o,v,brow(-8,2.6,'grin'),brow(13,-6.7,'cry'))
        mod=o.modifiers.new('Round brow contour','SUBSURF')
        mod.levels=2; mod.render_levels=2
def material(name,c,rough=.37):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=rough
    return m
enamel=material('Warm ivory enamel',(.91,.80,.66))
dark=material('Inner mouth',(.041,.006,.011),.6)
# Give the mouth bag a separate lining using distance along the mesh from the internal walls.
inside=dist(lip_seeds([14869,14868,14894,14895,15131]))
body.data.materials.append(dark)
for f in body.data.polygons:
    vs=list(f.vertices); c=p[vs].mean(0)
    if c[1]>-30 and inside[vs].mean()<8.8 and abs(c[0])<18:
        f.material_index=len(body.data.materials)-1
def mesh(name,v,faces,m):
    me=bpy.data.meshes.new(name);me.from_pydata((np.array(v)*.001).tolist(),[],faces);me.update()
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o);me.materials.append(m)
    for f in me.polygons:f.use_smooth=True
    return o
# Continuous dental arches with gentle scalloping between adjacent incisors.
for lower in [False,True]:
    v=[]; faces=[]
    for i in range(81):
        t=i/40-1; x=22*t; y=-31.8+21*t*t
        z=(738.8 if lower else 740.1)+2.6*t*t
        sc=.29*(.5+.5*math.cos(x*2*math.pi/5.7))**5
        edge=z+(-sc if lower else sc)
        for yy,zz in [(y+2.2,edge), (y+.45,edge),(y,edge+(-.55 if lower else .55)),(y+.5,edge+(-5 if lower else 7)),(y+3,edge+(-5 if lower else 7))]:
            v.append([x,yy,zz])
        if i:
            for j in range(4):
                a=(i-1)*5+j;faces.append((a,a+1,a+6,a+5))
    o=mesh('Lower dental arch' if lower else 'Upper dental arch',v,faces,enamel)
    if lower:
        q=np.array(v); g=np.zeros_like(q); c=g.copy();g[:,2]=.8;c[:,2]=-8.2;c[:,1]=1.6
        keypair(o,q,g,c)
S.frame_start=1;S.frame_end=69;S.render.fps=24
S.frame_set(47);bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
tree=BVHTree.FromPolygons([body.matrix_world@v.co for v in body.evaluated_get(deps).data.vertices],[list(f.vertices) for f in body.data.polygons])
water=material('Tears | Caribbean blue',(.008,.40,.77),.25)
def tear(side):
    verts=[]; faces=[]
    for j in range(36):
        t=j/35
        x=side*(28.5+6.2*np.sin(t*2.8)-.7*t)
        z=781.5-42*t
        width=(4.6+2.8*np.sin(np.pi*t))*(.04+.96*np.sin(np.pi*np.clip(t*2.9,0,.5))) * (1 if t<.78 else max(.025,np.sqrt(max(0,1-((t-.78)/.22)**2))))
        for k in range(9):
            u=k/4-1; X=x+u*width
            if t>.78: X-=side*2.7*smooth((t-.78)/.22)
            hit=tree.ray_cast(Vector((X*.001,-.10,z*.001)),Vector((0,1,0)))[0]
            Y=(hit.y*1000 if hit else -16)-.85-1.4*(1-u*u)
            verts.append([X,Y,z])
            if j and k:
                a=j*9+k;faces.append((a-10,a-9,a,a-1))
    o=mesh('Cheek tear '+str(side),verts,faces,water)
    v=np.array(verts)
    rest=v.copy();rest[:,1]+=9
    rest[:,2]=776+(v[:,2]-776)*.015
    rest[:,0]=side*28+(v[:,0]-side*28)*.08
    for vt,co in zip(o.data.vertices,rest):vt.co=co*.001
    # Follow the animated cheek at each stage of the tear's descent.
    shapes=[]
    for f,amount in [(40,.035),(43,.35),(47,1),(58,1),(62,.6),(65,.12)]:
        S.frame_set(f); bpy.context.view_layer.update()
        pose=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        skin=BVHTree.FromPolygons([body.matrix_world@vt.co for vt in pose.data.vertices],faces_body)
        arr=v.copy()
        for i,(X,Y,Z) in enumerate(v):
            u=(i%9)/4-1
            arr[i,2]=781.5+(Z-781.5)*amount
            arr[i,0]=side*28.5+(X-side*28.5)*(.15+.85*math.sqrt(amount))
            hit=depth(skin,arr[i,0],arr[i,2])
            if hit is not None: arr[i,1]=hit-.65-1.15*(1-u*u)
        shapes.append((f,key(o,'Tear | '+str(f),arr)))
    for j,(_,k) in enumerate(shapes):
        curve(k,[(f,float(j==i)) for i,(f,_) in enumerate(shapes)])
        for fc in o.data.shape_keys.animation_data.action.fcurves:
            for pt in fc.keyframe_points: pt.interpolation='LINEAR'
    for f,hidden in [(1,True),(40,False),(66,True)]:
        o.hide_render=hidden;o.keyframe_insert(data_path='hide_render',frame=f)
        o.hide_viewport=hidden;o.keyframe_insert(data_path='hide_viewport',frame=f)
for side in [-1,1]:tear(side)
S=configure(640,640,24); S.use_nodes=False;S.render.film_transparent=False
at=(0,.005,.783)
front=camera('Portrait - front',(0,-.65,.783),at,.183)
quarter=camera('Portrait - three quarter',(.29,-.64,.798),at,.183)
light('Key | warm softbox',(-.22,-.36,1.06),at,9,(1,.92,.83),.32)
light('Fill | neutral',(.25,-.22,.83),at,3.5,(.83,.91,1),.28)
light('Hair | rim',(.12,.24,1.01),at,9,(1,.82,.7),.29)
S.camera=front
for f,n in [(1,'Neutral'),(15,'Grin'),(33,'Neutral'),(47,'Sob'),(69,'Neutral')]: S.timeline_markers.new(n,frame=f)
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective='CAMERA'
            a.spaces.active.overlay.show_overlays=False;a.spaces.active.show_gizmo=False
            a.spaces.active.shading.color_type='TEXTURE'
S.frame_set(15)
for im in list(bpy.data.images):
    if im.source=='FILE' and not im.size[0] and not Path(bpy.path.abspath(im.filepath)).is_file(): bpy.data.images.remove(im)
bpy.ops.file.pack_all()
S.render.filepath='//portrait'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Waitress_Cycles.blend'))
S.render.engine='CYCLES'
S.render.resolution_percentage=70; S.cycles.samples=6
for f,n,cam in [(15,'grin',front),(47,'sob',front),(47,'side',quarter),(39,'transition',front)]:
    S.camera=cam;S.frame_set(f);S.render.filepath=str(ROOT/'checks'/('draft_'+n+'.png'));bpy.ops.render.render(write_still=True)





