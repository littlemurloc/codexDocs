bl_info={'name':'Y3 关卡布局与山门同步','author':'GateWalkLab','version':(0,7,0),'blender':(4,2,0),'location':'3D View > N > Y3','category':'Import-Export'}
import bpy,math,uuid,json,sys,subprocess,time
from mathutils import Matrix
from . import engine as e, portable
from bpy.props import BoolProperty,EnumProperty
from bpy.types import Operator,Panel

def snap(x,y):
    return 1.3*min(1,max(0,(abs(x)-8)/4))*min(1,max(0,(y-2)/6))
def marker(scene,name,loc,size,shape,color):
    o=bpy.data.objects.new(name,None)
    scene.collection.objects.link(o)
    o.empty_display_type=shape
    o.empty_display_size=1
    o.location=loc
    o.scale=size
    o.show_name=True
    o.show_in_front=True
    o.color=color
    return o
def select(ctx,o):
    for a in ctx.selected_objects:a.select_set(False)
    o.select_set(True)
    ctx.view_layer.objects.active=o
def collect(scene):
    e.require(scene.get('gatewalk_version')==5 and scene.unit_settings.scale_length==1,'请打开配套的山门场景')
    rows=[]
    for obj in scene.objects:
        if obj.type!='MESH':continue
        name=obj.name
        e.require(name in e.REFERENCE or name.startswith('GW_Tree_'),'请用面板添加松树，无法识别 '+name)
        m=obj.matrix_world
        yaw=math.atan2(m[1][0],m[0][0])
        s=m.to_scale().x
        expected=Matrix.Rotation(yaw,3,'Z') @ Matrix.Scale(s,3)
        e.require(max(abs(expected[i][j]-m[i][j]) for i in range(3) for j in range(3))<1e-5,'仅支持 Z 轴转动和正等比缩放')
        rows.append(dict(name=name,asset=obj.data.name,xyz=[round(v,4) for v in m.translation],
                         yaw=round(math.degrees(yaw),3)%360,scale=round(s,4)))
    e.validate(rows)
    markers=None
    if scene.gw_trial:
        def pos(o):
            e.require(o.type=='EMPTY','标记类型错误')
            return [round(v,4) for v in o.matrix_world.translation[:2]]
        m=scene.objects['Encounter'].matrix_world
        e.require(all(abs(m[i][j])<.0001 for i in range(3) for j in range(3) if i!=j),'触发区不支持旋转')
        enemies=[pos(o) for o in sorted(scene.objects,key=lambda o:o.name) if o.name.startswith('GW_Enemy_')]
        markers=dict(spawn=pos(scene.objects['Spawn']),area=pos(scene.objects['Encounter'])+[round(m[0][0],4),round(m[1][1],4)],enemies=enemies)
    return dict(layout=rows,markers=markers)
class GW_OT_edit(Operator):
    bl_idname='gatewalk.edit'
    bl_label='编辑山门场景'
    bl_options={'REGISTER','UNDO'}
    mode:EnumProperty(items=[(k,k,'') for k in ['TREE','ENEMY','REMOVE','SNAP','START','AREA']])
    def execute(self,context):
        sc=context.scene
        try:
            e.require(sc.get('gatewalk_version')==5,'请打开配套场景')
            x,y,_=sc.cursor.location
            suffix=uuid.uuid4().hex[:10]
            if self.mode=='TREE':
                o=bpy.data.objects.new('GW_Tree_'+suffix,sc.objects['G3_Pine'].data)
                sc.collection.objects.link(o)
                o.location=(x,y,snap(x,y))
                select(context,o)
            elif self.mode=='ENEMY':
                select(context,marker(sc,'GW_Enemy_'+suffix,(x,y,.15),(.55,.55,.55),'SPHERE',(1,.17,.06,1)))
            elif self.mode in ('START','AREA'):
                select(context,sc.objects['Spawn' if self.mode=='START' else 'Encounter'])
            else:
                o=context.active_object
                e.require(o and o.name in sc.objects,'请先选择对象')
                if self.mode=='SNAP':
                    e.require(o.type=='MESH' and o.data.name=='G3_Pine' and o.parent is None,'请选择独立松树')
                    o.location.z=snap(*o.location[:2])
                else:
                    e.require(o.name.startswith(('GW_Tree_','GW_Enemy_')) and len(o.users_scene)==1,'仅可移除面板新增的树或刷怪点')
                    bpy.data.objects.remove(o,do_unlink=True)
            return {'FINISHED'}
        except Exception as ex:
            self.report({'ERROR'},str(ex))
            return {'CANCELLED'}
def summary(r):
    return '新增 %d   移动 %d   删除 %d|阻挡 +%d / -%d   脚本%s'%(len(r['create']),len(r['move']),len(r['delete']),len(r['block']),len(r['clear']),'更新' if r['script'] else '不变')
_running=None
def finish(sc,apply,data,r):
    sc['gw_preview']='' if apply else json.dumps(dict(data=data,result=r))
    if r.get('restored'):
        sc['gw_result']='已回退上次导入'
        return
    if 'fingerprint' in r:
        sc['gw_result']=('同步完成|' if apply else '预览结果|')+('新增 %d  移动 %d  删除 %d|阻挡 +%d / -%d  地形 %d|资源导入 %d  标记%s'%(r['create'],r['move'],r['delete'],r['block'],r['clear'],r['terrain'],r['imports'],'更新' if r['markers'] else '不变'))
        print(json.dumps(r,ensure_ascii=False))
        return
    sc['gw_result']=('同步完成|' if apply else '预览结果|')+summary(r)
    if r['delete']:sc['gw_result']+='|'+ '|'.join(r['delete'][:5])
    print('GateWalk',json.dumps(r,ensure_ascii=False))
def poll():
    global _running
    if _running is None:return None
    proc,sc,job,t0=_running
    if proc.poll() is None:
        return .35
    _running=None
    try:
        raw=proc.stdout.read()
        if proc.returncode:raise RuntimeError(raw.decode('utf8','replace')[-200:])
        response=json.loads(raw)
        if not response['ok']:raise RuntimeError(response['error'])
        finish(sc,job['apply'],job['data'],response['result'])
    except Exception as exc:
        try:
            sc['gw_preview']=''
            sc['gw_result']='已停止|'+str(exc)[:150]
        except ReferenceError:pass
        print('GateWalk error',exc)
    finally:proc.stdout.close()
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type=='VIEW_3D':a.tag_redraw()
    return None
class GW_OT_offline(Operator):
    bl_idname='gatewalk.offline'
    bl_label='离线检查布局'
    bl_description='只读取当前 Blender 场景和本地文件，不连接或启动 Y3'
    def execute(self,context):
        sc=context.scene
        sc['gw_preview']=''
        try:
            context.view_layer.update()
            data=collect(sc)
            blocks=e.footprint(data['layout'])
            e.verify_trunks(data['layout'],blocks)
            markers=data['markers']
            if markers:e.script_for(markers,blocks)
            sc['gw_result']='离线检查通过|摆件 %d   阻挡格 %d|刷怪点 %d   尚未同步'%(len(data['layout']),len(blocks),len(markers['enemies']) if markers else 0)
            return {'FINISHED'}
        except Exception as ex:
            sc['gw_result']='离线检查未通过|'+str(ex)[:140]
            self.report({'ERROR'},str(ex))
            return {'CANCELLED'}
class GW_OT_sync(Operator):
    bl_idname='gatewalk.sync'
    bl_label='同步 Y3 关卡'
    bl_description='先核对变更，再保存测试地图。同步期间请勿编辑地图'
    revert:BoolProperty(default=False,options={'SKIP_SAVE'})
    def invoke(self,ctx,event):
        if self.revert:return ctx.window_manager.invoke_confirm(self,event)
        return self.execute(ctx)
    apply:BoolProperty(default=False,options={'SKIP_SAVE'})
    def execute(self,context):
        global _running
        sc=context.scene
        try:
            e.require(_running is None,'正在同步')
            context.view_layer.update()
            independent=sc.get('gatewalk_version')!=5
            data=json.loads(json.dumps(portable.project_job(sc))) if independent else collect(sc)
            confirm=None
            if self.apply:
                prev=json.loads(sc.get('gw_preview') or '{}')
                e.require(prev.get('data')==data,'布局已变化，请先预览差异')
                confirm=prev['result']
            job=dict(data=data,apply=self.apply,confirm=confirm,independent=independent,revert=self.revert)
            sc['gw_preview']=''
            sc['gw_result']='正在连接 Y3'
            proc=subprocess.Popen([sys.executable,'-B',str(e.P/'worker.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            proc.stdin.write(json.dumps(job).encode())
            proc.stdin.close()
            _running=(proc,sc,job,time.monotonic())
            if bpy.app.background:
                while poll() is not None:time.sleep(.12)
                e.require(not sc['gw_result'].startswith('已停止'),sc['gw_result'])
            else:
                bpy.app.timers.register(poll,first_interval=.2,persistent=True)
            return {'FINISHED'}
        except Exception as ex:
            sc['gw_preview']=''
            sc['gw_result']='已停止|'+str(ex)[:100]
            self.report({'ERROR'},str(ex))
            return {'CANCELLED'}
class GW_PT_panel(Panel):
    bl_idname='GW_PT_panel'
    bl_label='Y3 关卡布局'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Y3'
    def draw(self,context):
        ui=self.layout
        sc=context.scene
        if _running is not None:
            ui.label(text='Y3 正在处理，请保持场景打开',icon='TIME')
            return
        if sc.get('gatewalk_version')!=5:
            portable.draw(ui,sc)
            return
        ui.label(text='GateWalkLab  /  test',icon='WORLD')
        if _running is not None:
            ui.label(text='正在保存副本' if _running[2]['apply'] else '正在核对场景',icon='TIME')
            ui.label(text='保持场景打开，完成后自动更新')
            return
        b=ui.box()
        b.label(text='摆件与地面阻挡',icon='OUTLINER_OB_MESH')
        b.operator('gatewalk.edit',text='在游标处添加松树',icon='ADD').mode='TREE'
        b.operator('gatewalk.edit',text='所选松树贴地').mode='SNAP'
        b.operator('gatewalk.edit',text='移除新增树或刷怪点',icon='REMOVE').mode='REMOVE'
        b=ui.box()
        b.prop(sc,'gw_trial',text='进区刷怪试跑')
        if sc.gw_trial:
            row=b.row(align=True)
            row.operator('gatewalk.edit',text='选出生点').mode='START'
            row.operator('gatewalk.edit',text='选触发区').mode='AREA'
            b.operator('gatewalk.edit',text='在游标处加刷怪点',icon='ADD').mode='ENEMY'
            b.label(text='写入副本试跑脚本',icon='FILE_SCRIPT')
        else:b.label(text='同步时恢复原试跑脚本')
        portable.draw_export(ui,sc)
        for line in sc.get('gw_result','批量编辑完成后再连接 Y3').split('|'):
            for i in range(0,len(line),23):ui.label(text=line[i:i+23])
        ui.operator('gatewalk.sync',text='连接已有 Y3 并预览',icon='VIEWZOOM').apply=False
        row=ui.row()
        row.enabled=bool(sc.get('gw_preview'))
        row.scale_y=1.35
        row.operator('gatewalk.sync',text='同步并保存副本',icon='FILE_TICK').apply=True
classes=(portable.GW_OT_align,portable.GW_OT_place,portable.GW_OT_export,GW_OT_edit,GW_OT_offline,GW_OT_sync,GW_PT_panel)
def register():
    for cls in classes:bpy.utils.register_class(cls)
    portable.setup()
    bpy.types.Scene.gw_trial=BoolProperty(default=False,name='进区刷怪试跑')
def unregister():
    portable.teardown()
    del bpy.types.Scene.gw_trial
    for cls in reversed(classes):bpy.utils.unregister_class(cls)
