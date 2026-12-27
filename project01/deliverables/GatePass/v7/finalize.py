import bpy,json
from pathlib import Path
from gatewalk_y3 import pipeline as p, portable
P=Path(__file__).resolve().parent
sc=bpy.context.scene
profile=portable.get_profile(sc)
profile['models']['OP_Land']['model_id']=p.read(P/'live-result.json')['models']['OP_Land']['id']
p.write(P/'outpost-profile.json',profile)
sc['gw_profile']=json.dumps(profile,ensure_ascii=False)
sc['gw_result']='山林前哨 | 请先预览实际改动'
sc['gw_preview']=''
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Frontier.blend'))
