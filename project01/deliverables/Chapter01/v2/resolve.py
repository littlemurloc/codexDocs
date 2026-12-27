import bpy,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent.parent/'GatePass/v7'))
import gatewalk_y3 as addon
addon.register()
sc=bpy.context.scene
layout=json.loads((P/'Y3/layout.json').read_bytes())
sc['gw_profile']=json.dumps(layout['profile'],ensure_ascii=False)
sc['gw_result']='EmbersLab · 已核对 8 组模型 | 本地编号仅适用于该副本'
sc.gw_asset='C1_Fort'
assert not sc.gw_project
assert Path(bpy.path.abspath(sc.gw_assets)).resolve()==P/'Y3/assets'
assert addon.portable.compile_current(sc)['instances']==layout['instances']
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Y3/Embers.blend'),compress=True)
print('ready')
