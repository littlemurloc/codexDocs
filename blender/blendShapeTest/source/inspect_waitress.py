"""Read-only anatomy and rig audit for the candidate Waitress asset."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import ROOT, camera, configure, light

OUT = ROOT / "research" / "waitress_review"
OUT.mkdir(parents=True, exist_ok=True)
MODE = sys.argv[sys.argv.index("--") + 1]
if MODE not in {"blend", "fbx", "inventory", "section"}:
    raise ValueError(f"Unknown audit mode: {MODE}")


def vec(value):
    return [round(float(x), 5) for x in value]


def world_points(obj):
    loc = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get("co", loc.ravel())
    matrix = np.array(obj.matrix_world)
    return loc @ matrix[:3, :3].T + matrix[:3, 3]


def parts(obj, coords):
    source = np.empty((len(obj.data.edges), 2), np.int32)
    obj.data.edges.foreach_get("vertices", source.ravel())
    parents = list(range(len(coords)))

    def root(i):
        while i != parents[i]:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for a, b in source.tolist():
        p, q = root(a), root(b)
        if p != q:
            parents[q] = p
    labels = np.array([root(i) for i in range(len(coords))])
    ids, counts = np.unique(labels, return_counts=True)
    bounds = []
    for i in np.argsort(-counts)[:28]:
        chunk = coords[labels == ids[i]]
        bounds.append({"vertices": int(counts[i]), "min": vec(chunk.min(0)), "max": vec(chunk.max(0))})
    return len(ids), bounds


def audit():
    bpy.context.view_layer.update()
    entries = []
    for obj in bpy.context.scene.objects:
        item = {"name": obj.name, "type": obj.type, "parent": obj.parent.name if obj.parent else None,
                "origin": vec(obj.matrix_world.translation), "hide_render": obj.hide_render,
                "hide_viewport": obj.hide_viewport, "hidden_in_layer": obj.hide_get(),
                "modifiers": [{"name": m.name, "type": m.type} for m in obj.modifiers]}
        if obj.type == "MESH" and len(obj.data.vertices):
            coords = world_points(obj)
            count, bounds = parts(obj, coords)
            item.update(vertices=len(coords), faces=len(obj.data.polygons), min=vec(coords.min(0)),
                        max=vec(coords.max(0)), components=count, largest_components=bounds,
                        materials=[s.name for s in obj.material_slots],
                        quad_faces=sum(len(p.vertices) == 4 for p in obj.data.polygons),
                        shape_keys=[{"name": k.name, "value": round(k.value, 4)} for k in obj.data.shape_keys.key_blocks]
                        if obj.data.shape_keys else [],
                        vertex_groups=[g.name for g in obj.vertex_groups])
        elif obj.type == "ARMATURE":
            item["bones"] = [{"name": b.name, "head_world": vec(obj.matrix_world @ b.head_local),
                              "tail_world": vec(obj.matrix_world @ b.tail_local)}
                             for b in obj.data.bones]
        entries.append(item)
    report = {
        "blender": bpy.app.version_string, "source": MODE, "frame": bpy.context.scene.frame_current,
        "objects": entries,
        "actions": [{"name": action.name, "frames": vec(action.frame_range)} for action in bpy.data.actions],
        "textures": [{"name": i.name, "path": i.filepath, "size": list(i.size), "packed": bool(i.packed_file),
                      "exists": Path(bpy.path.abspath(i.filepath, library=i.library)).is_file()}
                     for i in bpy.data.images if i.source == "FILE"],
    }
    name = "blend" if MODE == "inventory" else MODE
    report["source"] = name
    (OUT / f"{name}_inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def anatomy(mesh):
    xyz = world_points(mesh)
    mesh.data.calc_loop_triangles()
    triangles = np.empty((len(mesh.data.loop_triangles), 3), np.int32)
    mesh.data.loop_triangles.foreach_get("vertices", triangles.ravel())
    faces = xyz[triangles]
    profiles = {}
    for offset in (.00013, .00813, .01413, .02013):
        for_side = faces[(faces[:, :, 0].min(1) < offset) & (faces[:, :, 0].max(1) > offset)]
        segments = []
        for tr in for_side:
            hits = []
            for a, b in zip(tr, np.roll(tr, 1, axis=0)):
                if (a[0] < offset) == (b[0] < offset):
                    continue
                hit = a + (b-a) * ((offset-a[0])/(b[0]-a[0]))
                hits.append(vec(hit[1:]))
            if hits and any(.715 < yz[1] < .766 for yz in hits):
                segments.append(hits)
        profiles[str(offset)] = segments
    edge_counts = {}
    for poly in mesh.data.polygons:
        for edge in poly.edge_keys:
            edge_counts[edge] = edge_counts.get(edge, 0) + 1
    front_boundaries = [edge for edge, count in edge_counts.items() if count == 1 and
                        all(abs(xyz[v,0]) < .060 and xyz[v,1] < .025 and xyz[v,2] > .715 for v in edge)]
    (OUT / "mouth_sections.json").write_text(json.dumps({
        "source": mesh.name, "coordinates": "Y and Z in Blender world space",
        "boundary_edges_front_face": len(front_boundaries),
        "sections": profiles}, indent=2), encoding="utf-8")
    # Section diagram based on actual mesh intersections, enlarged to show
    # the fold behind the lip seam and distinguish it from the neck surface.
    def point(pair):
        y, z = pair
        return f"{90+(y+.051)*10500:.2f},{88+(.768-z)*7800:.2f}"

    section = []
    for ab in profiles["0.00013"]:
        if all(-.051 <= y <= .009 and .708 <= z <= .768 for y, z in ab):
            a, b = map(point, ab)
            section.append(f'<polyline points="{a} {b}"/>')
    graphic = """<svg xmlns="http://www.w3.org/2000/svg" width="755" height="560" viewBox="0 0 755 560">
<rect width="755" height="560" fill="#17222f"/>
<g font-family="Microsoft YaHei,Segoe UI,sans-serif" fill="#e5eef6">
 <text x="30" y="43" font-size="25">嘴部中央截面 · Waitress.blend</text>
 <text x="37" y="81" font-size="14">脸外 ←</text><text x="593" y="81" font-size="14">→ 脸内</text>
 <text x="36" y="535" font-size="14">青线为 body2 三角面的实际交线，仅显示嘴周区域。二维截面按轴分别放大。</text>
</g>
<rect x="27" y="96" width="695" height="405" rx="10" fill="#1e2d3e"/>
<g fill="none" stroke="#88e4d7" stroke-width="2.7" stroke-linecap="round">""" + "".join(section) + """</g>
<g font-family="Microsoft YaHei,Segoe UI,sans-serif" fill="#e5eef6">
 <text x="450" y="203" font-size="17">嘴后有连续的内折网格</text>
 <text x="41" y="382" font-size="17">闭合唇缝</text>
</g>
<g fill="none" stroke="#f7bb78" stroke-width="1.8">
 <path d="M444 208 L420 222 L391 307"/><circle cx="391" cy="307" r="4"/>
 <path d="M109 367 L145 343 L226 291"/><circle cx="226" cy="291" r="4"/>
</g></svg>"""
    (OUT / "mouth_section.svg").write_text(graphic, encoding="utf-8")


def preview():
    for obj in list(bpy.context.scene.objects):
        if obj.hide_get() or obj.type in {"LIGHT", "CAMERA"}:
            obj.hide_render = True
    scene = configure(620, 620, 28)
    scene.use_nodes = False
    scene.render.film_transparent = False
    center = Vector((0, .005, .781))
    front = camera("Audit front", (0, -.65, .781), center, .172)
    quarter = camera("Audit quarter", (.36, -.60, .801), center, .172)
    light("Audit key", (-.22,-.36,1.06), center, 9, (1,.92,.83), .32)
    light("Audit fill", (.25,-.22,.83), center, 3.5, (.83,.91,1), .28)
    light("Audit edge", (.12,.24,1.01), center, 9, (1,.82,.7), .29)

    def render(name, cam):
        scene.camera = cam
        scene.render.filepath = str(OUT / name)
        bpy.ops.render.render(write_still=True)

    render("neutral_front.png", front)
    render("neutral_quarter.png", quarter)
    # Test rotation in memory around bounding-box centres, since source object
    # origins are at the character root. This does not add a rig to the asset.
    from mathutils import Matrix
    for name in ("eyeLeft", "eyeRigh"):
        eye = scene.objects[name]
        xyz = world_points(eye)
        pivot = Vector((xyz.max(0)+xyz.min(0))/2)
        eye.matrix_world = (Matrix.Translation(pivot) @ Matrix.Rotation(.28,4,"Z") @
                            Matrix.Translation(-pivot) @ eye.matrix_world)
    render("gaze_test.png", front)


if MODE == "fbx":
    folder, = [p for p in ROOT.iterdir() if p.is_dir() and (p / "Waitress.fbx").is_file()]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(folder / "Waitress.fbx"))
if MODE != "section":
    audit()
if MODE == "blend":
    anatomy(bpy.data.objects["body2"])
    preview()
elif MODE == "section":
    anatomy(bpy.data.objects["body2"])
