"""Scene authoring for independent, offline-only map profiles."""
import bpy,math,uuid,json
from mathutils import Matrix
from pathlib import Path
from . import layout
from bpy.props import EnumProperty,StringProperty
from bpy.types import Operator

def get_profile(sc):
    if sc.get('gatewalk_version')==5:return layout.profile(layout.P/'gate.json')
    path=sc.gw_config.strip()
    if path:return layout.profile(Path(bpy.path.abspath(path)))
    if 'gw_profile' in sc:return json.loads(sc['gw_profile'])
    return layout.profile(layout.P/'outpost.json')

def read(sc):
    layout.need(sc.unit_settings.scale_length==1,'场景单位需设为 1 米')
    rows=[]
    empties={}
    for o in sc.objects:
        if o.type=='EMPTY':
            key=o.get('gw_kind')
            if key:
                m=o.matrix_world
                if key=='AREA':
                    layout.need(all(abs(m[i][j])<.0001 for i in range(3) for j in range(3) if i!=j),'矩形区域不支持旋转')
                    point=[*m.translation[:2],m[0][0],m[1][1]]
                else:point=m.translation[:2]
                empties.setdefault(key,[]).append((o.name,[round(v,5) for v in point]))
            continue
        if o.type!='MESH' or o.get('gw_skip'):continue
        m=o.matrix_world
        yaw=math.atan2(m[1][0],m[0][0])
        scale=m.to_scale().x
        expected=Matrix.Rotation(yaw,3,'Z') @ Matrix.Scale(scale,3)
        layout.need(max(abs(expected[i][j]-m[i][j]) for i in range(3) for j in range(3))<1e-5,'仅支持水平旋转和正等比缩放 '+o.name)
        rows.append(dict(name=o.name,asset=o.get('gw_asset',o.data.name),xyz=[round(v,5) for v in m.translation],scale=round(scale,5),yaw=round(math.degrees(yaw),4)%360))
    markers=None
    if empties:
        layout.need(len(empties.get('START',[]))==len(empties.get('AREA',[]))==1,'需要一个出生点和一个触发区')
        markers=dict(spawn=empties['START'][0][1],area=empties['AREA'][0][1],enemies=[v for n,v in sorted(empties.get('ENEMY',[]))])
    return dict(layout=rows,markers=markers)

def selected(ctx,o):
    for item in ctx.selected_objects:item.select_set(False)
    o.select_set(True)
    ctx.view_layer.objects.active=o

def mark(sc,kind,x,y):
    layout.need(kind=='ENEMY' or not any(o.get('gw_kind')==kind for o in sc.objects),'已有同类标记')
    label,shape,size={'START':('出生点','SINGLE_ARROW',(1,1,2)),'AREA':('触发区','CUBE',(3,2,.4)),'ENEMY':('刷怪点','SPHERE',(.42,)*3)}[kind]
    o=bpy.data.objects.new(label,None)
    sc.collection.objects.link(o)
    o['gw_kind']=kind
    o.location=(x,y,.05)
    o.empty_display_type=shape
    o.scale=size
    o.show_in_front=True
    o.show_name=True
    o.lock_rotation=(True,)*3
    o.lock_location=(False,False,True)
    return o

class GW_OT_place(Operator):
    bl_idname='gatewalk.place'
    bl_label='编辑离线场景'
    bl_options={'REGISTER','UNDO'}
    action:EnumProperty(items=[(v,v,'') for v in ['ADD','BIND','START','AREA','ENEMY','REMOVE','IGNORE']])
    def execute(self,ctx):
        sc=ctx.scene
        try:
            layout.need(not sc.get('gatewalk_version'),'仅适用于独立模板')
            x,y,z=sc.cursor.location
            obj=ctx.active_object
            act=self.action
            if act in ('START','AREA','ENEMY'):
                selected(ctx,mark(sc,act,x,y))
            elif act=='REMOVE':
                layout.need(obj and obj.get('gw_created') and len(obj.users_scene)==1,'请选择面板新增的摆件')
                bpy.data.objects.remove(obj,do_unlink=True)
            elif act=='IGNORE':
                layout.need(obj and obj.type=='MESH','请选择网格')
                obj['gw_skip']=not obj.get('gw_skip',False)
            else:
                asset=sc.gw_asset.strip()
                layout.need(asset in get_profile(sc)['models'],'请填写配置中的模型键')
                if act=='ADD':
                    mesh=next((o.data for o in sc.objects if o.type=='MESH' and o.get('gw_asset',o.data.name)==asset),None) or bpy.data.meshes.get(asset)
                    layout.need(mesh is not None,'请先绑定样本或加载同名网格')
                    obj=bpy.data.objects.new(asset+'_'+uuid.uuid4().hex[:7],mesh)
                    sc.collection.objects.link(obj)
                    obj.location=(x,y,z)
                    obj['gw_created']=True
                    selected(ctx,obj)
                layout.need(obj and obj.type=='MESH','请选择网格')
                obj['gw_asset']=asset
                obj['gw_skip']=False
            sc['gw_result']='布局已变更，请检查'
            return {'FINISHED'}
        except Exception as ex:
            self.report({'ERROR'},str(ex))
            return {'CANCELLED'}

def compile_current(sc):
    p=get_profile(sc)
    if sc.get('gatewalk_version')==5:
        from . import collect
        data=collect(sc)
    else:data=read(sc)
    compiled=layout.compile_scene(p,data)
    if sc.get('gatewalk_version')==5:
        from . import engine
        engine.script_for(data['markers'],set(compiled['ground_cells']),offline=True)
    return compiled

class GW_OT_export(Operator):
    bl_idname='gatewalk.export'
    bl_label='检查与导出'
    write:bpy.props.BoolProperty(default=False,options={'SKIP_SAVE'})
    def execute(self,ctx):
        sc=ctx.scene
        try:
            ctx.view_layer.update()
            bundle=compile_current(sc)
            sc['gw_preview']=''
            msg='摆件 %d   阻挡 %d 格'%(len(bundle['instances']),len(bundle['ground_cells']))
            msg+=('|可达 · 路线 %.2f 米'%bundle['path_m']) if bundle['path'] else '|未配置路线'
            if self.write:
                layout.need(bpy.data.filepath or not sc.gw_output.startswith('//'),'请先保存场景或指定绝对输出目录')
                layout.need(bool(sc.gw_output.strip()),'请选择导出目录')
                folder=Path(bpy.path.abspath(sc.gw_output))
                dest=layout.export(bundle,folder)
                msg+='|已导出 '+dest.name
                self.report({'INFO'},str(dest))
            sc['gw_result']=msg
            return {'FINISHED'}
        except Exception as ex:
            sc['gw_result']='检查未通过|'+str(ex)[:150]
            self.report({'ERROR'},str(ex))
            return {'CANCELLED'}
def draw_export(ui,sc):
    b=ui.box()
    b.label(text='离线布局包',icon='PACKAGE')
    b.prop(sc,'gw_output',text='目录')
    row=b.row(align=True)
    row.operator('gatewalk.export',text='检查通路').write=False
    row.operator('gatewalk.export',text='导出 ZIP',icon='EXPORT').write=True
def draw(ui,sc):
    ui.label(text='独立场景  /  离线',icon='WORLD')
    ui.prop(sc,'gw_config',text='配置')
    try:
        p=get_profile(sc)
        ui.label(text=p['name'])
        for n,s in p['models'].items():
            ui.label(text=n+'   '+str(s['model_id']))
    except Exception:
        ui.label(text='检查配置路径和格式',icon='ERROR')
    ui.prop(sc,'gw_asset',text='模型键')
    row=ui.row(align=True)
    for k,t in [('BIND','绑定选中网格'),('ADD','游标处添加')]:
        row.operator('gatewalk.place',text=t).action=k
    row=ui.row(align=True)
    row.operator('gatewalk.place',text='切换忽略导出').action='IGNORE'
    row.operator('gatewalk.place',text='移除新增摆件').action='REMOVE'
    b=ui.box()
    b.label(text='在游标处创建标记')
    row=b.row(align=True)
    for k,t in [('START','出生点'),('AREA','触发区'),('ENEMY','刷怪点')]:
        row.operator('gatewalk.place',text=t).action=k
    draw_export(ui,sc)
    for line in sc.get('gw_result','只生成本地文件，不写入 Y3').split('|'):
        for i in range(0,len(line),23):ui.label(text=line[i:i+23])
def setup():
    bpy.types.Scene.gw_config=StringProperty(subtype='FILE_PATH',description='留空时使用场景内置配置，未提供时使用山林前哨')
    bpy.types.Scene.gw_output=StringProperty(subtype='DIR_PATH',default='//Y3_Exports/')
    bpy.types.Scene.gw_asset=StringProperty(default='G3_Pine')
def teardown():
    for k in ['gw_config','gw_output','gw_asset']:delattr(bpy.types.Scene,k)
