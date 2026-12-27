"""One selected Y3 map. All writes use the local editor's MCP service."""
from pathlib import Path
import json,math,time,hashlib,shutil,os,struct,uuid,re
if __package__:
    from . import layout,engine
else:
    import layout,engine
P=Path(__file__).resolve().parent
need=layout.need
def read(f):return json.loads(Path(f).read_bytes())
def key(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(x).hexdigest()
def signature(x):return sha(key(x).encode())
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    engine.commit(path,json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False).encode())
def chunks(seq,n=180):
    for i in range(0,len(seq),n):yield seq[i:i+n]
def coords(seq):return [dict(x=i,z=j) for i,j in sorted(seq)]
def tags(x):return {tuple(q) for q in x}
def same_land(a,b):
    return a.keys()==b.keys() and all(h==b[k][0] and (w is None)==(b[k][1] is None) for k,(h,w) in a.items())
def requested(state,actual):
    return {(x,z):(h,w) for x,z,h,w in state['requested']} if 'requested' in state else actual
def equal(a,b):
    return int(a['model_id'])==int(b['model_id']) and engine.same(a,b) and abs(a.get('pitch_deg',0))+abs(a.get('roll_deg',0))<.001
def prop(r):
    return {k:r[k] for k in ['name','model_id','pos_m','scale','yaw_deg']}
def stable(name):return 'YL_'+sha(name.encode())[:14]
def targets(path,level):
    root=Path(path).resolve()
    if root.name=='header.project':root=root.parent
    need((root/'header.project').is_file() and level and Path(level).name==level,'选择工程根目录及关卡文件夹名')
    m=(root/'maps'/level).resolve()
    need(m.parent==root/'maps' and (m/'header.map').is_file(),'未找到目标关卡')
    uid=read(m/'header.map')['id']
    gmp=m/(str(uid)+'.gmp')
    need(gmp.is_file(),'地图文件缺失')
    w,h=struct.unpack('<II',(m/'terrain.json').read_bytes()[:8])
    need(8<=w<=8192 and 8<=h<=8192,'不支持的地形文件')
    return root,m,gmp,w,h
def position(bundle,w,h):
    p=bundle['profile']
    x,y,z=p['origin_m']
    need(p['cell_m']==.5 and p['grid_origin']==[w*2+x*2,h*2+z*2],'Y3 地图尺寸与原点不符，请重新定位')
    a,b,c,d=bundle['grid_bounds']
    need(a>=4 and b>=4 and c<=4*w-4 and d<=4*h-4,'场景超出地图范围')
    return [(i,j) for i in range(a,c) for j in range(b,d)]
def terrain(bundle):
    out={}
    for s in bundle.get('terrain',[]):
        x,z,cm,water=s
        need(type(x)==type(z)==type(cm)==int and abs(cm)<=30000 and (water is None or type(water)==int and water>cm),'无效地形采样')
        need((x,z) not in out,'重复地形格')
        out[x,z]=(cm,water)
    return out
def asset_files(folder,spec):
    files=[]
    for k in ('fbx','base','mix'):
        name=spec[k]
        path=(folder/name).resolve()
        need(path.parent==folder.resolve() and path.is_file() and path.suffix.lower()==('.fbx' if k=='fbx' else '.png'),'缺少资源 '+name)
        files.append(path)
    return files
def mapped(root,folder,spec):
    inputs=asset_files(folder,spec)
    hashes=[sha(f.read_bytes()) for f in inputs]
    ref=signature([hashes,spec])
    modeldir=root/'custom/OriginalRes/model'
    for f in modeldir.glob('*.package/meta.json'):
        try:
            d=read(f)
            mat=d['materials'][0][0]
            tex=mat['source_path']
            if not d['source_path'].lower().endswith('.fbx'):continue
            files=[f.parent/name for name in [d['source_path'],tex['tBaseMap'],tex['tMixMap']]]
            if any(q.resolve().parent!=f.parent.resolve() or not q.is_file() for q in files):continue
            if spec['material']=='1' and not mat['name'].endswith('/M_PBR_Base'):continue
            if [sha(q.read_bytes()) for q in files]!=hashes:continue
            idx=int(d['id'])
            if (root/'editor_table/editormodel'/f'{idx}.json').is_file():return ref,idx
        except (ValueError,KeyError,IndexError,TypeError):continue
    return ref,None
class Session:
    def __init__(self,job,call=engine.call):
        self.job=job
        self.call=call
        self.root,self.m,self.gmp,self.w,self.h=targets(job['project'],job['level'])
        self.bundle=job['bundle']
        self.cells=position(self.bundle,self.w,self.h)
        self.dest=terrain(self.bundle)
        a,b,c,d=self.bundle['grid_bounds']
        need(all(a<=i*4<=c and b<=j*4<=d for i,j in self.dest),'地形范围越界')
        self.assets=Path(job.get('assets') or P/'assets').resolve()
        self.catalog=read(self.assets/'catalog.json') if (self.assets/'catalog.json').is_file() else {}
        self.namespace=signature([str(self.root),self.gmp.stem,job.get('slot','default')])[:12]
        self.folder=self.root.parent/'Y3-Layout-Backups'/self.namespace
        self.record=self.folder/'installed.json'
        self.state=read(self.record) if self.record.is_file() else {}
        self.prefix='YL'+self.namespace[:6]+'_'
        self.journal=None
        self.created_mark_ids=set()
    def check(self):
        m=self.call('get_map_info')
        need(Path(m['project_path']).resolve()==self.root and Path(m['map_path']).resolve()==self.m and m['map_name']==self.m.name and m['terrain_mode']==1 and (m['width'],m['height'])==(self.w+1,self.h+1),'当前编辑器工程、地图或地形模式与选项不符')
    def invoke(self,tool,**kw):
        self.check()
        try:r=self.call(tool,**kw)
        except json.JSONDecodeError as ex:
            if tool in ('save_editor','import_editor_fbx_model','add_point','add_rect_area') and ex.doc.startswith(('已','成功','添加','创建','摆放')):return ex.doc
            raise
        if isinstance(r,dict):need(r.get('success',True) and not any(r.get(k) for k in ['skipped','error','errors']) and r.get('ok',True),str(r)[:300])
        return r
    def save(self):
        prev=self.gmp.stat().st_mtime_ns
        self.invoke('save_editor')
        for _ in range(80):
            if self.gmp.stat().st_mtime_ns!=prev and self.gmp.stat().st_size:
                time.sleep(.4)
                return
            time.sleep(.25)
        raise RuntimeError('编辑器未确认保存')
    def models(self):
        result={}
        for row in self.bundle['instances']:
            k=row['asset']
            if k in result:continue
            if k in self.catalog:
                ref,idx=mapped(self.root,self.assets,self.catalog[k])
            else:
                idx=int(row['model_id'])
                need((self.root/'editor_table/editormodel'/f'{idx}.json').is_file(),'缺少本地模型映射 '+k)
                ref='id-'+str(idx)
            result[k]=dict(id=idx,signature=ref)
        return result
    def import_one(self,k,entry):
        spec=self.catalog[k]
        fbx,base,mix=asset_files(self.assets,spec)
        name='Y7_'+entry['signature'][:12]
        stage=self.journal/'assets'
        stage.mkdir(exist_ok=True)
        dest=stage/(name+'.fbx')
        shutil.copyfile(fbx,dest)
        slots=read(P/'textures.json')
        paths={label:(base if name=='PassColor.png' else mix).as_posix() for label,name in slots.items()}
        mapping=dict(name=name,model_name=name,resource_name=name,physic=False,
                     meshes=[dict(name=spec['mesh'],mesh_name=spec['mesh'],index=0,material=spec['material'],textures=paths)])
        write(dest.with_suffix('.json'),mapping)
        self.invoke('import_editor_fbx_model',fbx_path=dest.as_posix(),resource_map_json=dest.with_suffix('.json').as_posix())
        for _ in range(45):
            time.sleep(1)
            ref,idx=mapped(self.root,self.assets,spec)
            if idx and ref==entry['signature']:
                entry['id']=idx
                return
        raise RuntimeError('导入未完成或材质回读不一致 '+k)
    def objects(self):
        rows=self.invoke('get_scene_decorations')['decorations']
        return {o['id']:o for o in rows}
    def snapshot(self):
        allobj=self.objects()
        flags={}
        heights={}
        for batch in chunks(coords(self.cells)):
            for c in self.invoke('terrain_get_grid_flags',cells=batch)['cells']:
                flags[c['x'],c['z']]=c['obstacle_mask']
        for batch in chunks(coords(self.dest)):
            for c in self.invoke('terrain_get_block',cells=batch):
                need(not c['is_crack'],'目标包含裂缝')
                heights[c['x'],c['z']]=(c['detail_height'],c['water_height'] if c['has_water'] else None)
        need(len(flags)==len(self.cells) and len(heights)==len(self.dest),'回读不完整')
        return allobj,flags,heights
    def desired(self,models):
        out={}
        for r in self.bundle['instances']:
            o=prop(r)
            o['name']=self.prefix+stable(r['name'])[3:]
            o['model_id']=models[r['asset']]['id']
            out[o['name']]=o
        need(len(out)==len(self.bundle['instances']),'重复实例名')
        return out
    def logic(self):
        return read(self.m/'logicres.json')
    def markspec(self):
        m=self.bundle['markers']
        if not m:return {}
        return dict(spawn=[1024,m['spawn']],encounter=[2048,m['area_min'],m['area_max']],**{'enemy'+str(i):[1024,xy] for i,xy in enumerate(m['enemies'])})
    def profile_key(self):
        return signature([self.bundle['grid_bounds'],sorted(self.dest)])
    def diff(self,snap,models):
        objects,flags,heights=snap
        old=self.state
        need(not old or old['scope']==self.profile_key(),'范围变化，请先回退原导入或改用新区域')
        live={o['name']:o for o in objects.values() if o['name'].startswith(self.prefix)}
        need(len(live)==sum(o['name'].startswith(self.prefix) for o in objects.values()),'实例名重复')
        need(set(live)==set(old.get('objects',{})),'插件管理的摆件已被外部增删')
        for n,o in live.items():
            before=old['objects'][n]
            need(o['id']==before['id'] and equal(before,o),'已被手动编辑 '+n)
        target=self.desired(models)
        changed={n for n in live.keys()&target.keys() if live[n]['model_id']!=str(target[n]['model_id']) and int(live[n]['model_id'])!=target[n]['model_id']}
        add=sorted((target.keys()-live.keys())|changed)
        remove=sorted((live.keys()-target.keys())|changed)
        move=sorted(n for n in (live.keys()&target.keys())-changed if not equal(live[n],target[n]))
        goal=tags(self.bundle['ground_cells'])
        need(goal<=flags.keys(),'阻挡超出范围')
        ground={k for k,v in flags.items() if v&32}
        prev=tags(old.get('owned',[]))
        need(prev<=ground,'已管理的阻挡有缺失')
        external=ground-prev
        need(not external.intersection(tags(self.bundle['path'])),'目标存在障碍挡住规划路线')
        if old:
            need(heights=={(x,z):(h,w) for x,z,h,w in old['heights']},'地形已被外部修改')
        else:
            need(not any(w is not None for h,w in heights.values()),'目标存在原有水体，换一块空地')
            if heights:
                x0,z0,x1,z1=self.bundle['grid_bounds']
                for o in objects.values():
                    x,_,z=o['pos_m']
                    need(not (x0-4<=2*(x+self.w)<=x1+4 and z0-4<=2*(z+self.h)<=z1+4),'目标地形已有其他摆件 '+o['name'])
        logic=self.logic()
        for n,info in old.get('markers',{}).items():
            need(logic[str(info['type'])].get(str(info['id']))==info['data'],'标记发生外部修改 '+n)
        last=requested(old,heights)
        return dict(create=add,delete=remove,move=move,block=sorted(goal-ground),clear=sorted(prev-goal),
                    terrain=[k for k,v in self.dest.items() if last[k]!=v],markers=self.markspec()!=old.get('spec',{}),
                    imports=[k for k,v in models.items() if not v['id']],owned=sorted(goal-external),
                    fingerprint=signature([self.job,models,sorted(objects.values(),key=lambda o:o['id']),sorted(flags.items()),sorted(heights.items()),old,logic]))

    def backup(self,snap,report):
        folder=self.folder/str(time.time_ns())
        folder.mkdir(parents=True)
        self.journal=folder
        shutil.copytree(self.m,folder/'map')
        objs,flags,heights=snap
        write(folder/'before.json',dict(project=str(self.root),level=self.m.name,uid=self.gmp.stem,state=self.state,
              objects=list(objs.values()),grid=[[i,j,v] for (i,j),v in flags.items()],terrain=[[i,j,*v] for (i,j),v in heights.items()],report=report))
        write(folder/'status.json',{'stage':'pending'})
    def set_terrain(self,src,dest):
        change=[k for k,v in dest.items() if v!=src[k]]
        erase=[k for k in change if src[k][1] is not None]
        for batch in chunks(coords(erase)):self.invoke('terrain_erase_plain_water_block',cells=batch)
        land=[dict(x=x,z=z,detail_height=dest[x,z][0],radius=1) for x,z in change if src[x,z][0]!=dest[x,z][0]]
        for batch in chunks(land):self.invoke('terrain_hill_flat_block',cells=batch)
        water=[dict(x=x,z=z,detail_height=dest[x,z][1],radius=1) for x,z in change if dest[x,z][1] is not None]
        for batch in chunks(water):self.invoke('terrain_set_plain_water_block',cells=batch,water_type=0)
    def set_grid(self,src,dest):
        for mode,active in [('add',True),('remove',False)]:
            points=[k for k,v in dest.items() if bool(v&32)==active and bool(src[k]&32)!=active]
            for batch in chunks(coords(points)):self.invoke('terrain_set_grid_flags',cells=batch,mode=mode,size=1,flags=['ground'])
    def place(self,target):
        live={o['name']:o for o in self.objects().values() if o['name'].startswith(self.prefix)}
        drop=[o['id'] for n,o in live.items() if n not in target or int(o['model_id'])!=int(target[n]['model_id'])]
        if drop:self.invoke('delete_decorations',ids=drop)
        new=[dict(prop(o),stick_to_ground=False) for n,o in target.items() if n not in live or live[n]['id'] in drop]
        for batch in chunks(new,50):
            res=self.invoke('add_decoration',items=batch)
            need(res['applied']==len(batch),'摆件没有全部创建')
        live={o['name']:o for o in self.objects().values() if o['name'].startswith(self.prefix)}
        changes=[]
        for n,o in target.items():
            if not equal(live[n],o):
                changes.append(dict(id=live[n]['id'],pos_m=o['pos_m'],absolute_height=o['pos_m'][1],stick_to_ground=False,
                                    yaw_deg=o['yaw_deg'],scale=o['scale']))
        for batch in chunks(changes,50):self.invoke('update_decorations',items=batch)
    def remove_marks(self,records):
        entities=[dict(type=r['type'],unit_id=r['id']) for r in records]
        if entities:self.invoke('entity_delete_block',entities=entities)
    def create_marks(self,requested):
        for n,parts in requested.items():
            if parts[0]==1024:
                x,z=parts[1]
                res=self.invoke('add_point',pos_x=round(x*100),pos_y=round(z*100))
            else:res=self.invoke('add_rect_area',left_up_pos=[round(100*v) for v in parts[1]],right_bottom_pos=[round(100*v) for v in parts[2]])
            if isinstance(res,dict) and 'res_id' in res:self.created_mark_ids.add((parts[0],int(res['res_id'])))
    def match_marks(self,initial,requested):
        now=self.logic()
        fresh={(int(t),int(k)):v for t in ['1024','2048'] for k,v in now.get(t,{}).items() if k not in initial.get(t,{})}
        result={}
        def f(v):return v[0]+v[1]/4294967296
        for name,parts in requested.items():
            for (t,i),v in list(fresh.items()):
                if t!=parts[0]:continue
                x,_,z=map(f,v['pos']['items'])
                if math.dist((x,z),parts[1])>.02:continue
                if t==2048 and math.dist([x+f(v['width']['items']),z+f(v['height']['items'])],parts[2])>.02:continue
                result[name]=dict(type=t,id=i,data=v)
                del fresh[t,i]
                break
        need(len(result)==len(requested) and not fresh,'标记坐标校验失败 '+str([(t,i,v.get('pos')) for (t,i),v in fresh.items()])[:400])
        return result
    def summary(self,r):
        return {k:len(r[k]) for k in ['create','delete','move','clear','block','terrain','imports']}|dict(markers=r['markers'],fingerprint=r['fingerprint'])
    def preview(self):
        return self.summary(self.diff(self.snapshot(),self.models()))
    def apply(self,confirm):
        models=self.models()
        snap=self.snapshot()
        r=self.diff(snap,models)
        need(self.summary(r)==confirm,'预览已过期，请重新预览')
        if not any(r[k] for k in ('create','delete','move','clear','block','terrain','imports','markers')):return dict(confirm,writes=0)
        self.backup(snap,r)
        original,flags,heights=snap
        targetflags=flags.copy()
        for c in r['block']:targetflags[c]|=32
        for c in r['clear']:targetflags[c]&=~32
        initial=self.logic()
        markrefs=self.state.get('markers',{})
        try:
            for k in r['imports']:self.import_one(k,models[k])
            target=self.desired(models)
            need(self.snapshot()==snap,'资源导入期间地图发生变化')
            self.created_mark_ids.clear()
            self.set_terrain(requested(self.state,heights),self.dest)
            self.place(target)
            self.set_grid(flags,targetflags)
            if r['markers']:
                self.remove_marks(markrefs.values())
                if markrefs:
                    self.save()
                    initial=self.logic()
                    need(all(str(v['id']) not in initial[str(v['type'])] for v in markrefs.values()),'旧标记未移除')
                self.create_marks(self.markspec())
            self.save()
            if r['markers']:markrefs=self.match_marks(initial,self.markspec())
            end,grid,land=self.snapshot()
            actual={o['name']:o for o in end.values() if o['name'].startswith(self.prefix)}
            need(set(actual)==set(target) and all(equal(actual[n],o) for n,o in target.items()),'摆件回读失败')
            need(grid==targetflags,'阻挡回读失败 '+str([k for k in grid if grid[k]!=targetflags[k]][:5]))
            need(same_land(land,self.dest),'地形回读失败 '+str([(k,v,self.dest[k]) for k,v in land.items() if v!=self.dest[k]][:8]))
            need({k:v for k,v in end.items() if not v['name'].startswith(self.prefix)}=={k:v for k,v in original.items() if not v['name'].startswith(self.prefix)},'其他摆件被改变')
            installed=dict(scope=self.profile_key(),objects=actual,markers=markrefs,spec=self.markspec(),owned=r['owned'],
                           requested=[[i,j,*v] for (i,j),v in self.dest.items()],heights=[[i,j,*v] for (i,j),v in land.items()],models=models,backup=str(self.journal))
            write(self.record,installed)
            self.state=read(self.record)
            write(self.journal/'status.json',dict(stage='applied',state=installed))
            return dict(confirm,verified=True,backup=str(self.journal),models=models)
        except Exception as ex:
            write(self.journal/'status.json',dict(stage='failed',error=str(ex)))
            try:
                self.rollback(self.journal,failed=True)
            except Exception as recovery:
                raise RuntimeError(f'{ex} | 自动恢复未完成 {recovery}，备份 {self.journal}') from recovery
            raise RuntimeError(f'{ex} | 地图已回退，备份 {self.journal}') from ex
    def rollback(self,folder,failed=False):
        folder=Path(folder).resolve()
        need(folder.parent==self.folder.resolve(),'不属于当前导入任务')
        old=read(folder/'before.json')
        need(old['project']==str(self.root) and old['level']==self.m.name and old['uid']==self.gmp.stem,'备份与目标不一致')
        snap=self.snapshot()
        orig=old['state']
        masks={(i,j):v for i,j,v in old['grid']}
        land={(i,j):(h,w) for i,j,h,w in old['terrain']}
        need(land.keys()==snap[2].keys() and masks.keys()==snap[1].keys(),'回退范围不一致')
        if not failed:
            changed=tags(old['report']['block']) | tags(old['report']['clear'])
            need(all(v==(masks[k]^32 if k in changed else masks[k]) for k,v in snap[1].items()),'区域阻挡已被手动修改，停止回退')
            need(str(folder)==self.state.get('backup') and read(folder/'status.json')['stage']=='applied','只允许回退最近一次导入')
            need(same_land(snap[2],self.dest) and all((v&~32)==(masks[k]&~32) for k,v in snap[1].items()),'回退前地形或标记位已变化')
            self.diff(snap,self.models())
        logic=self.logic()
        prior=read(folder/'map/logicres.json')
        fresh=[dict(type=int(t),id=int(i)) for t in ['1024','2048'] for i in logic.get(t,{}) if i not in prior.get(t,{})]
        if failed:
            fresh=[q for q in fresh if (q['type'],q['id']) in self.created_mark_ids]
        if fresh:
            if not failed:need({o['id'] for o in fresh}<={o['id'] for o in self.state['markers'].values()},'存在其他新增标记')
            self.remove_marks(fresh)
        missing={n:orig['spec'][n] for n,o in orig.get('markers',{}).items() if str(o['id']) not in logic.get(str(o['type']),{})}
        self.set_terrain(self.dest if same_land(snap[2],self.dest) else snap[2],requested(orig,land))
        if failed:
            touched=tags(old['report']['block']) | tags(old['report']['clear'])
            self.set_grid(snap[1],{k:masks[k] for k in touched})
        else:self.set_grid(snap[1],masks)
        self.place(orig.get('objects',{}))
        if missing:self.create_marks(missing)
        self.save()
        if missing:orig['markers'].update(self.match_marks(logic,missing))
        objs,actual,heights=self.snapshot()
        restored={o['name']:o for o in objs.values() if o['name'].startswith(self.prefix)}
        need(actual==masks and land==heights and set(restored)==set(orig.get('objects',{})) and all(equal(restored[n],orig['objects'][n]) for n in restored),'回退校验失败')
        need(all(str(v['id']) not in self.logic().get(str(v['type']),{}) for v in fresh),'标记未完全回退')
        if orig:orig['objects']=restored
        write(self.record,orig)
        self.state=orig
        write(folder/'status.json',dict(stage='restored'))
        return dict(restored=True,backup=str(folder))
