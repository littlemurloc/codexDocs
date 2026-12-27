"""Offline layout compiler. No Y3 connection or Blender imports."""
from pathlib import Path
from collections import deque
import math,json,html,os,zipfile,time
P=Path(__file__).resolve().parent
def need(test,msg):
    if not test:raise ValueError(msg)
def vector(seq,n,label):
    need(isinstance(seq,(list,tuple)) and len(seq)==n and all(type(v) in (int,float) and math.isfinite(v) for v in seq),label)
    return seq
def profile(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def transform(p,xyz):
    x,y,h=vector(xyz,3,'无效位置')
    ox,oh,oz=p['origin_m']
    return [round(a,5) for a in (ox+x,oh+h,oz-y)]
def grid(p,xy):
    x,y=xy
    i,j=p['grid_origin']
    s=p['cell_m']
    return math.floor(i+x/s),math.floor(j-y/s)
def center(p,ij):
    i,j=ij
    x,z=p['grid_origin']
    return (i+.5-x)*p['cell_m'],(z-j-.5)*p['cell_m']
def box_cells(p,x,y,w,h,angle):
    need(w>0 and h>0,'阻挡矩形尺寸必须大于零')
    c,s=math.cos(angle),math.sin(angle)
    dx,dy=(abs(c)*w+abs(s)*h)/2,(abs(c)*h+abs(s)*w)/2
    i,j=grid(p,(x-dx,y+dy))
    ii,jj=grid(p,(x+dx,y-dy))
    need((ii-i+1)*(jj-j+1)<=300000,'矩形超出网格容量')
    result=set()
    for a in range(i,ii+1):
        for b in range(j,jj+1):
            u,v=center(p,(a,b))
            u-=x
            v-=y
            lx,ly=round(c*u+s*v,9),round(c*v-s*u,9)
            if -w/2<=lx<w/2 and -h/2<=ly<h/2:result.add((a,b))
    return result or {grid(p,(x,y))}
def footprint(p,r):
    name=r['name']
    asset=r['asset']
    need(asset in p['models'],'缺少模型映射 '+asset)
    spec=p['models'][asset]
    x,y,h=vector(r['xyz'],3,name)
    k,yaw=vector([r['scale'],r['yaw']],2,name)
    need(0<k<=100,'无效缩放 '+name)
    a=math.radians(yaw)
    kind=spec['shape']
    if name in p.get('static_instances',[]) or kind=='none':return set()
    if kind=='circle':
        radius=spec['radius']
        need(math.isfinite(radius) and radius>0,'无效半径')
        radius=max(radius*k,p['cell_m']*.72)
        i,j=grid(p,(x,y))
        n=math.ceil(radius/p['cell_m'])
        need(n<=256,'半径超出网格容量')
        return {(u,v) for u in range(i-n,i+n+1) for v in range(j-n,j+n+1)
                if math.dist(center(p,(u,v)),(x,y))<radius}
    need(kind in ('box','parts'),'未知碰撞形状 '+kind)
    boxes=spec['boxes'] if kind=='parts' else [[0,0,*spec['size']]]
    need(0<len(boxes)<=128,'组合碰撞需要 1 至 128 个矩形')
    cells=set()
    c,s=math.cos(a),math.sin(a)
    for box in boxes:
        u,v,w,d=vector(box,4,'矩形格式错误')
        cells.update(box_cells(p,x+k*(c*u-s*v),y+k*(s*u+c*v),w*k,d*k,a))
    return cells
def limits(p):
    need(p.get('version')==1,'配置版本不支持')
    vector(p['origin_m'],3,'无效世界原点')
    need(all(type(n)==int for n in vector(p['grid_origin'],2,'无效网格原点')),'网格原点必须为整数')
    l,b,r,t=vector(p['bounds'],4,'无效边界')
    step=p['cell_m']
    need(type(step) in (int,float) and math.isfinite(step) and step>0 and l<r and b<t,'边界或网格大小错误')
    need(all(abs(v/step-round(v/step))<1e-7 for v in (l,b,r,t)),'场景边界必须与网格对齐')
    i,j=p['grid_origin']
    a,b,c,d=i+round(l/step),j-round(t/step),i+round(r/step),j-round(b/step)
    need(a>=0 and b>=0 and 0<(c-a)*(d-b)<=262144,'网格范围越界或超过 262144 格')
    return a,b,c,d
def build_grid(p,rows):
    a,b,c,d=limits(p)
    def fits(q):return a<=q[0]<c and b<=q[1]<d
    blocks=set()
    for box in p.get('blocked_rects',[]):
        l,lo,r,hi=vector(box,4,'固定矩形错误')
        blocks.update(box_cells(p,(l+r)/2,(lo+hi)/2,r-l,hi-lo,0))
    need(all(map(fits,blocks)),'固定阻挡越界')
    shapes={}
    for r in rows:
        name=r['name']
        need(name and name not in shapes,'摆件名重复 '+name)
        need(fits(grid(p,r['xyz'][:2])),'摆件中心越界 '+name)
        cells=footprint(p,r)
        need(all(map(fits,cells)),'阻挡越界 '+name)
        shapes[name]=cells
        blocks.update(cells)
    return blocks,shapes
def route(bounds,blocks,start,goal):
    a,b,c,d=bounds
    queue=deque([start])
    prev={start:None}
    while queue:
        x,y=queue.popleft()
        if (x,y)==goal:
            path=[]
            cur=goal
            while cur is not None:
                path.append(cur)
                cur=prev[cur]
            return path[::-1]
        for pt in ((x,y-1),(x+1,y),(x-1,y),(x,y+1)):
            if a<=pt[0]<c and b<=pt[1]<d and pt not in blocks and pt not in prev:
                prev[pt]=(x,y)
                queue.append(pt)
    raise ValueError('出生点至触发区中心没有可走路径')
def compile_scene(p,data):
    rows=sorted(data['layout'],key=lambda r:r['name'])
    bounds=limits(p)
    blocks,shapes=build_grid(p,rows)
    instances=[]
    for r in rows:
        key=r['asset']
        model=p['models'][key]['model_id']
        need(type(model)==int and model>0,'无效模型编号 '+key)
        instances.append(dict(name=r['name'],asset=key,model_id=model,pos_m=transform(p,r['xyz']),
                              scale=[r['scale']]*3,yaw_deg=round(r['yaw']%360,4),stick_to_ground=False,
                              cells=len(shapes[r['name']])))
    markers=data.get('markers')
    world=None
    path=[]
    if markers:
        x,y=vector(markers['spawn'],2,'出生点无效')
        u,v,w,h=vector(markers['area'],4,'触发区无效')
        l,b,r,t=p['bounds']
        need(w>0 and h>0 and l<=u-w and u+w<=r and b<=v-h and v+h<=t,'触发区越界或尺寸无效')
        need(abs(x-u)>w or abs(y-v)>h,'出生点不能位于触发区内')
        mobs=markers['enemies']
        seen=set()
        for label,xy in [('出生点',(x,y)),('触发区中心',(u,v))]+[('刷怪点 '+str(i+1),m) for i,m in enumerate(mobs)]:
            px,py=vector(xy,2,label)
            ij=grid(p,(px,py))
            need(bounds[0]<=ij[0]<bounds[2] and bounds[1]<=ij[1]<bounds[3],label+' 越界')
            need(ij not in blocks,label+' 位于阻挡格 '+str(ij))
            need(ij not in seen,label+' 与其他标记重合')
            seen.add(ij)
        def pair(a,b):return transform(p,(a,b,0))[::2]
        world=dict(spawn=pair(x,y),area_min=pair(u-w,v+h),area_max=pair(u+w,v-h),enemies=[pair(*m) for m in mobs])
        path=route(bounds,blocks,grid(p,(x,y)),grid(p,(u,v)))
    return dict(schema='gatewalk.layout/1',name=p['name'],instances=instances,profile=p,
                markers=world,grid_bounds=bounds,ground_cells=sorted(blocks),path=path,
                path_m=round(max(0,len(path)-1)*p['cell_m'],4))
def export(bundle,folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    name='Y3-'+time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns())[-6:]
    dest=folder/(name+'.zip')
    files={'layout.json':bundle,'profile.json':bundle['profile'],
           'placements.json':{'items':[{k:r[k] for k in ['name','model_id','pos_m','scale','yaw_deg','stick_to_ground']} for r in bundle['instances']]},
           'ground.json':dict(flags=['ground'],mode='add',size=1,cells=[dict(x=i,z=j) for i,j in bundle['ground_cells']]),
           'terrain.json':bundle.get('terrain',[]),'markers.json':bundle['markers']}
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for k,obj in files.items():z.writestr(k,json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False))
        z.writestr('preview.html',preview(bundle))
    return dest
def preview(bundle):
    payload=json.dumps(bundle,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    return (P/'preview.html').read_text(encoding='utf8').replace('/*BUNDLE*/',payload)
