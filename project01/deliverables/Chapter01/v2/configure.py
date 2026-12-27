import bpy,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'GatePass/v7'))
import gatewalk_y3
gatewalk_y3.register()
sc=bpy.context.scene
sc.gw_level='EntryMap';sc.gw_assets='//assets/';sc.gw_origin=(0,.035,0);sc.gw_slot='chapter01';sc.gw_project='';sc.gw_asset='C1_Drum'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Chapter01.blend'),compress=True)
