"""Load the panel for a single Blender session, without changing startup preferences."""
import bpy,sys,importlib
from pathlib import Path
root=Path(__file__).resolve().parent
if 'gatewalk_y3' not in sys.modules or not hasattr(bpy.types,'GW_PT_panel'):
    sys.path.insert(0,str(root))
    try:
        addon=importlib.import_module('gatewalk_y3')
        addon.register()
    finally:
        sys.path.pop(0)
if not hasattr(bpy.types,'GW_PT_panel') or not hasattr(bpy.types,'GATEWALK_OT_export'):
    raise RuntimeError('Panel unavailable')
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.show_region_ui=True
        for region in a.regions:
            if region.type=='UI' and hasattr(region,'active_panel_category'):
                try:region.active_panel_category='Y3'
                except (TypeError,RuntimeError,AttributeError):pass
print('GateWalk panel ready',bpy.context.scene.get('gatewalk_version'))

