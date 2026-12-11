"""Project confirmed editor anchors onto the original neutral head surface."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
FILE_ID = "blendshapeTest-neutral-front-800"
RADIUS = .63 / 2
SIDE = 800
CAMERA = (0, -3, .635)


def main(source, output):
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    image = data.get("image", {})
    if (data.get("schema"), image.get("id"), image.get("width"), image.get("height"),
        image.get("origin"), data.get("side_convention")) != (
            "blender-face-anchors/v1", FILE_ID, SIDE, SIDE, "top-left", "character"):
        raise ValueError("Annotations must match the neutral front image in the editor")
    obj = bpy.context.scene.objects.get("material")
    if obj is None or obj.type != "MESH" or obj.data.shape_keys is not None:
        raise ValueError("Open checkpoints/01_import.blend for the original neutral surface")
    tree = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
    inverse = obj.matrix_world.inverted()
    direction = (inverse.to_3x3() @ Vector((0, 1, 0))).normalized()
    seen, projected = set(), []
    for anchor in data["anchors"]:
        name, u, v = anchor["id"], anchor["x"], anchor["y"]
        if name in seen or not (0 <= u <= SIDE and 0 <= v <= SIDE):
            raise ValueError(f"Duplicate or out-of-frame anchor: {name}")
        seen.add(name)
        if anchor.get("confirmed") is not True:
            continue
        depth_origin = Vector((CAMERA[0] + (u / SIDE * 2 - 1) * RADIUS,
                               CAMERA[1], CAMERA[2] + (1 - v / SIDE * 2) * RADIUS))
        hit, _, polygon, _ = tree.ray_cast(inverse @ depth_origin, direction)
        projected.append({
            "id": name, "group": anchor["group"], "image_px": [u, v],
            "model_xyz": list(obj.matrix_world @ hit) if hit else None,
            "polygon": polygon, "status": "candidate_surface" if hit else "no_hit",
            "note": anchor.get("note", ""),
        })
    record = {
        "schema": "blender-face-anchor-projection/v1", "source": source.name,
        "coordinates": "surface points in imported Blender world space",
        "limitations": "First visible surface only; review hair occlusion; not eyeball or jaw pivots.",
        "notes": data.get("notes", ""), "anchors": projected,
    }
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Projected {sum(p['model_xyz'] is not None for p in projected)}/{len(projected)} confirmed anchors")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    source = Path(args[0]) if args else ROOT / "research/face_anchors_user.json"
    output = Path(args[1]) if len(args) > 1 else source.with_name("face_anchors_projected.json")
    main(source, output)
