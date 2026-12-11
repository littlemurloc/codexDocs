"""Import the supplied FBX into a clean Blender background process."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(ROOT / "blendshapeTest.fbx"))
bpy.context.view_layer.update()
report = []
for obj in bpy.context.scene.objects:
    item = {"name": obj.name, "type": obj.type, "parent": obj.parent.name if obj.parent else None}
    if obj.type == "MESH":
        box = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        item.update(vertices=len(obj.data.vertices), faces=len(obj.data.polygons),
                    min=[min(v[i] for v in box) for i in range(3)],
                    max=[max(v[i] for v in box) for i in range(3)],
                    materials=[s.name for s in obj.material_slots],
                    keys=list(obj.data.shape_keys.key_blocks.keys()) if obj.data.shape_keys else [],
                    groups=len(obj.vertex_groups))
    if obj.type == "ARMATURE":
        item["bones"] = list(obj.data.bones.keys())
    report.append(item)
images = [{"name": i.name, "path": i.filepath, "size": list(i.size),
           "packed": bool(i.packed_file)} for i in bpy.data.images]
(ROOT / "asset_inventory.json").write_text(json.dumps({"objects": report, "images": images}, indent=2))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
(ROOT / "checkpoints").mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "checkpoints/01_import.blend"), compress=True)
