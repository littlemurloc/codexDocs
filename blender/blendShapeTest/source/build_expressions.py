"""Build editable expression poses on the supplied fused avatar mesh."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import ROOT, OUT, camera, configure, light, still

STYLE = json.loads((ROOT / "expression_targets.json").read_text())
STATE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "poses"
NAMES = ("Grin", "Cry")


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def seam(x):
    return .5105 + .0065 * np.clip(abs(x) / .076, 0, 1) ** 1.8


def material(name, rgb, rough=.4):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def place_key(obj, name, coords):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    key = obj.shape_key_add(name=name, from_mix=False)
    key.data.foreach_set("co", np.asarray(coords, dtype=np.float32).ravel())
    return key


def points(obj):
    data = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get("co", data.ravel())
    return data


def surgical_seam(obj):
    """Open a narrow cut along the existing lip seam, keeping UVs on both sides."""
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    candidates = [f for f in bm.faces if all(
        abs(v.co.x) < .081 and v.co.y < -.297 and .500 < v.co.z < .529 for v in f.verts)]
    if not candidates:
        raise ValueError("The expected lip region is absent from this mesh")
    verts = {v for f in candidates for v in f.verts}
    edges = {e for f in candidates for e in f.edges}
    for v in verts:
        v.co.z -= seam(v.co.x)
    result = bmesh.ops.bisect_plane(
        bm, geom=list(verts) + list(edges) + candidates,
        dist=0.000001, plane_co=(0, 0, 0), plane_no=(0, 0, 1))
    cut = [e for e in result["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    neighbors = {}
    for e in cut:
        a, b = e.verts
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    ends = [v for v in neighbors if len(neighbors[v]) == 1]
    if len(ends) != 2 or any(len(n) > 2 for n in neighbors.values()):
        raise ValueError(f"Lip cut should be one chain. Got {len(cut)} edges and {len(ends)} endpoints")
    first = min(ends, key=lambda v: v.co.x)
    chain, previous = [first], None
    while True:
        following = [n for n in neighbors[chain[-1]] if n != previous]
        if not following:
            break
        previous = chain[-1]
        chain.append(following[0])
    if len(chain) != len(neighbors):
        raise ValueError("Disconnected lip cut")
    lower = {v: bm.verts.new(v.co) for v in chain[1:-1]}
    uv = list(bm.loops.layers.uv.values())
    lower_faces = {f for v in lower for f in v.link_faces if
                   sum(q.co.z for q in f.verts) < -0.000001}
    for f in lower_faces:
        new_face = bm.faces.new([lower.get(v, v) for v in f.verts])
        new_face.smooth, new_face.material_index = f.smooth, f.material_index
        for a, b in zip(f.loops, new_face.loops):
            for layer in uv:
                b[layer].uv = a[layer].uv
    replaced = {e for f in lower_faces for e in f.edges}
    for f in lower_faces:
        bm.faces.remove(f)
    for e in replaced:
        if e.is_valid and not e.link_faces:
            bm.edges.remove(e)
    restore = verts | set(chain) | set(lower.values())
    for v in restore:
        v.co.z += seam(v.co.x)
    bm.verts.index_update()
    upper_indices = [v.index for v in chain]
    lower_indices = [lower.get(v, v).index for v in chain]
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return np.array(upper_indices), np.array(lower_indices)


def deform(xyz, style, region, upper=None):
    x, y, z = xyz.T
    dx = np.zeros_like(x)
    dy = np.zeros_like(x)
    dz = np.zeros_like(x)
    mode = STYLE[style][region]
    if region == "Mouth":
        a = abs(x)
        across = np.clip(a / .079, 0, 1)
        gap = (1 - np.clip((a / .080) ** 2, 0, 1)) ** 1.4
        s = z - seam(x)
        if upper is None:
            upper = s >= 0
        front = 1 - smooth(-.286, -.174, y)
        lip = (1 - smooth(.012, .105, abs(s))) * (1 - smooth(.074, .175, a)) * front
        corner = across ** 1.65
        asym = 1 + mode["asymmetry"] * np.clip(x / .085, -1, 1)
        corner *= 1 - smooth(.084, .161, a)
        if style == "Cry":
            jaw_height = smooth(.315, .494, z)
            jaw_width = 1 - smooth(.080, .170, a)
            jaw_gate = np.where(upper, 1 - gap, 1)
            jaw_gate *= 1 - smooth(.514, .584, z)
            dz = mode["lower"] * jaw_height * jaw_width * jaw_gate * front
            upper_arch = (1 - np.clip((a / .080) ** 4, 0, 1)) ** 1.4
            dz += lip * (mode["corner_lift"] * corner * asym +
                         upper_arch * np.where(upper, mode["upper"], 0))
        else:
            dz = lip * (mode["corner_lift"] * corner * asym +
                        gap * np.where(upper, mode["upper"], mode["lower"]))
        dx = x * lip * mode["width"]
        dy = lip * mode["recession"] * across ** 2
        chin = ((1 - smooth(.065, .185, a)) * smooth(.305, .45, z)
                * (1 - smooth(.46, .547, z)) * front)
        dz += mode["chin_drop"] * chin
        dy += mode["chin_recession"] * chin
        if style == "Grin":
            cheek = np.exp(-((a - .122) / .045) ** 2 - ((z - .564) / .036) ** 2)
            dz += .013 * cheek * front * asym
            dy -= .009 * cheek * front * asym
    elif region == "Lids":
        side = np.where(x < 0, -1, 1)
        center = np.where(x < 0, -.116, .121)
        t = (x - center) * side
        line = .673 + mode["arch"] * (1 - np.clip(abs(t) / .061, 0, 1) ** 2)
        gate = 1 - smooth(.055, .092, abs(t))
        gate *= smooth(.59, .643, z) * (1 - smooth(.709, .753, z))
        gate *= 1 - smooth(-.256, -.216, y)
        gate *= smooth(.040, .063, abs(x))
        closure = np.where(z > line, mode["upper"], mode["lower"])
        closure *= 1 + mode["asymmetry"] * side
        dz = (line - z) * gate * np.minimum(closure, .988)
    elif region == "Brows":
        a = abs(x)
        inner = 1 - smooth(.052, .122, a)
        shoulder = smooth(.025, .055, a) * (1 - smooth(.143, .177, a))
        local = shoulder * smooth(.692, .730, z) * (1 - smooth(.789, .863, z))
        face_depth = np.interp(a, [0, .06, .10, .15, .20], [-.326, -.322, -.314, -.292, -.263])
        skin = smooth(face_depth - .024, face_depth - .010, y) * (1 - smooth(face_depth + .014, face_depth + .040, y))
        asym = 1 + mode["asymmetry"] * np.sign(x)
        dz = local * skin * (mode["inner"] * inner + mode["outer"] * (1-inner)) * asym
        dx = local * skin * mode["pinch"] * np.sign(x) * inner
    return xyz + np.column_stack((dx, dy, dz))


def grid_object(name, coordinates, rows, columns, mat):
    faces = [(r * columns + c, r * columns + c + 1, (r + 1) * columns + c + 1,
              (r + 1) * columns + c) for r in range(rows-1) for c in range(columns-1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coordinates.tolist(), [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Surface UV")
    for loop in mesh.loops:
        row, col = divmod(loop.vertex_index, columns)
        uv.data[loop.index].uv = (col / (columns - 1), row / (rows - 1))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    for f in mesh.polygons:
        f.use_smooth = True
    return obj


def mouth_accessory(name, base, profiles, mat, region):
    def surface(upper, lower, styled):
        # Use the actual lip cut, so the lining remains behind both lips.
        u = upper[:, 0] / max(abs(upper[0, 0]), abs(upper[-1, 0]))
        envelope = np.maximum(0, 1 - u * u)
        gap = np.maximum(upper[:, 2] - lower[:, 2], 0)
        rows = []
        if region == "Cavity":
            offsets = [(0, 0), (.14, .018), (.32, .049), (.64, .051), (.86, .024), (1, 0)]
            for t, depth in offsets:
                p = (1-t) * upper + t * lower
                p[:, 1] += .00055 + depth * envelope * (1 if styled else 0)
                rows.append(p)
        else:
            span = 1 - smooth(.61, .92, abs(u))
            frac = STYLE[styled]["teeth_fraction"] if styled else 0
            for t in (0, .16, .62, 1):
                p = upper.copy()
                t0 = .075
                if region == "Lower teeth":
                    p = lower.copy()
                    p[:, 2] += gap * span * (t0 + t * frac * (.15 if styled == "Cry" else .32))
                else:
                    p[:, 2] -= gap * span * (t0 + t * frac)
                p[:, 1] += .006 + .008 * (1 - span) + .003 * (2*t-1)**2
                rows.append(p)
        return np.concatenate(rows), len(rows)

    xyz, rows = surface(*base, None)
    obj = grid_object(name, xyz, rows, len(base[0]), mat)
    for style, profile in profiles.items():
        new_xyz, _ = surface(*profile, style)
        place_key(obj, f"{style} Mouth", new_xyz)
    return obj


def tear_ribbon(head, side):
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(head, dg)
    side_factor = 1 if side == 1 else .92
    rows, cols = 33, 13
    vertices = []
    for t in np.linspace(0, 1, rows):
        for q in np.linspace(-1, 1, cols):
            spread = math.sin(math.pi * min(.99, .11 + t*.88)) ** .47
            width = (.023 + .016 * math.sin(math.pi*t)) * spread
            x = side*(.109 + .031 * math.sin(t * 1.73) + .006*t) + q*width
            z = .667 - t * .174 * side_factor - .006*(q*q)*(1-t)
            h, _, _, _ = tree.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
            if h is None:
                raise ValueError("Tear ribbon extends beyond face")
            y = h.y - (.0014 + .0043 * (1-q*q) * spread)
            vertices.append((x, y, z))
    xyz = np.array(vertices)
    posed = xyz.copy()
    # Tape the stylised water ribbons to the same cheeks and eyelids.
    for part in ("Mouth", "Lids"):
        posed += deform(xyz, "Cry", part) - xyz
    for k in list(head.data.shape_keys.key_blocks)[1:]:
        k.value = float(k.name.startswith("Cry"))
    bpy.context.view_layer.update()
    tree = BVHTree.FromObject(head, dg)
    for index, (x, y, z) in enumerate(posed):
        h, _, _, _ = tree.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
        if h is not None and abs(h.y - y) < .026:
            q = 2 * (index % cols) / (cols - 1) - 1
            posed[index, 1] = h.y - .0039 - .0023 * (1-q*q)
    for k in list(head.data.shape_keys.key_blocks)[1:]:
        k.value = 0
    water = bpy.data.materials.get("Tears | blue glass")
    obj = grid_object("Tear ribbon " + ("L" if side > 0 else "R"), xyz, rows, cols, water)
    place_key(obj, "Cry", posed)
    return obj


def mark_browse(scene, engine):
    scene.render.engine = engine
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.show_gizmo = False
                space.shading.type = "RENDERED" if engine == "BLENDER_EEVEE_NEXT" else "MATERIAL"
                space.shading.use_scene_world = True
                space.shading.use_scene_lights = True
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 7


def save(name):
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / name), compress=True)


def build_poses():
    scene = configure(700, 700, 20)
    obj = bpy.data.objects["material"]
    obj.name = "Avatar | face and hair"
    # The imported metallic map reads as a sheen on the pupils and skin.
    bsdf = obj.data.materials[0].node_tree.nodes.get("Principled BSDF")
    for link in list(bsdf.inputs["Metallic"].links):
        obj.data.materials[0].node_tree.links.remove(link)
    bsdf.inputs["Metallic"].default_value = 0
    bsdf.inputs["Specular IOR Level"].default_value = .26
    for link in list(bsdf.inputs["Roughness"].links):
        obj.data.materials[0].node_tree.links.remove(link)
    bsdf.inputs["Roughness"].default_value = .43
    upper, lower = surgical_seam(obj)
    xyz = points(obj)
    direction = xyz[:, 2] >= seam(xyz[:, 0])
    direction[upper], direction[lower] = True, False
    prof = {}
    for style in NAMES:
        for region in ("Mouth", "Lids", "Brows"):
            new_xyz = deform(xyz, style, region, direction)
            place_key(obj, f"{style} {region}", new_xyz)
            if region == "Mouth":
                prof[style] = (new_xyz[upper], new_xyz[lower])
    cavity = material("Mouth | inner shadow", (.047,.009,.018), .76)
    enamel = material("Mouth | warm enamel", (.83,.70,.57), .28)
    for region, mat in (("Cavity",cavity),("Upper teeth",enamel),("Lower teeth",enamel)):
        mouth_accessory("Mouth | " + region, (xyz[upper], xyz[lower]), prof, mat, region)
    water = material("Tears | blue glass", (.009,.31,.69), .18)
    bsdf = water.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Coat Weight"].default_value = .35
    bsdf.inputs["Emission Color"].default_value = (.006,.13,.35,1)
    bsdf.inputs["Emission Strength"].default_value = .19
    ribbons = [tear_ribbon(obj, side) for side in (-1,1)]
    at = Vector((0, -.11, .583))
    main = camera("Front", (0,-3,.554), (0,-.11,.554), 1.18)
    side = camera("Three quarter", (1.48,-2.45,.602), (0,-.11,.554), 1.18)
    light("Soft key", (-1.25,-2,1.85), at, 205, (1,.9,.8), 1.7)
    light("Cool fill", (1.1,-1.5,1.02), at, 85, (.75,.87,1), 1.5)
    light("Hair rim", (.5,.65,1.44), at, 160, (1,.80,.62), 1.25)
    scene.camera = main
    scene.render.filepath = "//renders/"
    bpy.context.view_layer.objects.active = obj
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    obj.select_set(True)
    for ribbon in ribbons:
        ribbon.hide_render = True
        ribbon.hide_viewport = True
    save("checkpoints/03_pose_rig.blend")
    still(scene, "02_neutral.png", main)
    for style in NAMES:
        for o in scene.objects:
            if o.type != "MESH" or not o.data.shape_keys:
                continue
            for k in list(o.data.shape_keys.key_blocks)[1:]:
                k.value = float(k.name.startswith(style))
        for ribbon in ribbons:
            ribbon.hide_render = style != "Cry"
            ribbon.hide_viewport = style != "Cry"
        still(scene, f"02_{style.lower()}_front.png", main)
        still(scene, f"02_{style.lower()}_quarter.png", side)
    print(f"LIP CUT: {len(upper)} rim vertices per side", flush=True)


def drive_key(target, head_keys, source):
    driver = target.driver_add("value").driver
    driver.type = "AVERAGE"
    var = driver.variables.new()
    var.name = "face_weight"
    var.targets[0].id_type = "KEY"
    var.targets[0].id = head_keys
    var.targets[0].data_path = head_keys.key_blocks[source].path_from_id("value")


def animate(scene, head, root):
    # Channels each have deliberately different attack and recovery times.
    tracks = {
        "Grin Brows": [(1,0),(4,.05),(9,.98),(13,.82),(23,.77),(29,.13),(33,0),(70,0)],
        "Grin Lids": [(1,0),(4,.06),(10,.93),(14,.87),(20,.93),(25,.76),(32,0),(70,0)],
        "Grin Mouth": [(1,0),(4,.015),(8,.36),(12,1),(16,.90),(22,.89),(26,.93),(29,.53),(33,0),(70,0)],
        "Cry Brows": [(1,0),(36,0),(41,.4),(45,.99),(50,.89),(56,.98),(61,.72),(67,.31),(70,0)],
        "Cry Lids": [(1,0),(36,0),(40,.23),(43,.96),(46,1),(50,1),(54,.996),(58,1),(62,.98),(66,.95),(70,0)],
        "Cry Mouth": [(1,0),(37,0),(41,.12),(45,.87),(47,1),(51,.73),(55,.99),(59,.81),(62,.95),(66,.54),(70,0)],
    }
    keys = head.data.shape_keys
    for channel, samples in tracks.items():
        key = keys.key_blocks[channel]
        for frame, value in samples:
            key.value = value
            key.keyframe_insert(data_path="value", frame=frame, group=channel.split()[0])
    keys.animation_data.action.name = "Face | Grin and Cry"
    keys.animation_data.action.use_fake_user = True
    for curve in keys.animation_data.action.fcurves:
        for k in curve.keyframe_points:
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    for frame, nod, tilt, turn, stretch in [
        (1,0,0,0,1),(5,2,-1,0,.989),(12,-4,-5,5,1.011),(17,-2,-3,4,1),
        (26,-1,-3,3,1),(33,0,0,0,1),(37,0,0,0,1),(42,6,1,-2,.974),
        (47,-3,-2,1,1.03),(51,0,1,0,.994),(55,-2,-1,1,1.018),
        (59,1,1,0,.997),(62,-2,0,-1,1.01),(67,2,0,0,.994),(70,0,0,0,1)
    ]:
        root.rotation_euler = tuple(map(math.radians, (nod,tilt,turn)))
        root.scale = (1-(stretch-1)*.32, 1, stretch)
        root.keyframe_insert(data_path="rotation_euler", frame=frame)
        root.keyframe_insert(data_path="scale", frame=frame)
    root.animation_data.action.name = "Head | anticipation and recoil"
    for name, frame in [("NEUTRAL",1),("GRIN • start",4),("GRIN • peak",12),
                        ("CRY • start",37),("CRY • peak",47),("REST",70)]:
        scene.timeline_markers.new(name, frame=frame)
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 70


def tear_animation(material):
    # The edge travels downward along the ribbon's UVs while its surface stays fitted.
    nodes, links = material.node_tree.nodes, material.node_tree.links
    flow = nodes.new("ShaderNodeValue")
    flow.label = "Tear front"
    flow.location = (-590, 170)
    fade = nodes.new("ShaderNodeValue")
    fade.label = "Tear visibility"
    fade.location = (-590, -80)
    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-810, -250)
    axes = nodes.new("ShaderNodeSeparateXYZ")
    axes.location = (-575, -245)
    links.new(uv.outputs["UV"], axes.inputs[0])
    difference = nodes.new("ShaderNodeMath")
    difference.operation = "SUBTRACT"
    difference.location = (-400, 140)
    links.new(flow.outputs[0], difference.inputs[0])
    links.new(axes.outputs["Y"], difference.inputs[1])
    soften = nodes.new("ShaderNodeMapRange")
    soften.interpolation_type = "SMOOTHSTEP"
    soften.inputs["From Min"].default_value = -.035
    soften.inputs["From Max"].default_value = .045
    soften.location = (-205, 225)
    links.new(difference.outputs[0], soften.inputs["Value"])
    opacity = nodes.new("ShaderNodeMath")
    opacity.operation = "MULTIPLY"
    opacity.location = (-10, 200)
    links.new(soften.outputs["Result"], opacity.inputs[0])
    links.new(fade.outputs[0], opacity.inputs[1])
    links.new(opacity.outputs[0], nodes.get("Principled BSDF").inputs["Alpha"])
    material.surface_render_method = "DITHERED"
    for socket, samples in [
        (flow.outputs[0], [(1,-.08),(42,-.08),(44,.17),(47,1.05),(55,1.05),(64,1.05),(70,1.05)]),
        (fade.outputs[0], [(1,0),(42,0),(45,1),(64,1),(68,.4),(70,0)])
    ]:
        for frame, value in samples:
            socket.default_value = value
            socket.keyframe_insert(data_path="default_value", frame=frame)
    material.node_tree.animation_data.action.name = "Tears | fall and clear"


def finish():
    scene = bpy.context.scene
    head = bpy.data.objects["Avatar | face and hair"]
    root = bpy.data.objects.new("Head performance", None)
    scene.collection.objects.link(root)
    root.location = (0,-.145,.54)
    bpy.context.view_layer.update()
    for o in list(scene.objects):
        if o.type == "MESH":
            world = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = world
            if o.name.startswith("Mouth | "):
                for k in list(o.data.shape_keys.key_blocks)[1:]:
                    drive_key(k, head.data.shape_keys, k.name)
            if o.name.startswith("Tear ribbon"):
                o.hide_render = o.hide_viewport = False
                drive_key(o.data.shape_keys.key_blocks["Cry"], head.data.shape_keys, "Cry Mouth")
    # Expose selection and preserve the main camera for playback.
    animate(scene, head, root)
    tear_animation(bpy.data.materials["Tears | blue glass"])
    scene.camera = bpy.data.objects["Front"]
    scene.frame_set(12)
    scene.render.filepath = "//renders/"
    scene.cycles.samples = 32
    scene["Study"] = "2D expression references: Grin / Cry, hand-directed shape keys"
    mark_browse(scene, "CYCLES")
    save("expressions_cycles.blend")
    mark_browse(scene, "BLENDER_EEVEE_NEXT")
    scene.eevee.taa_render_samples = 48
    save("expressions_realtime.blend")


if STATE == "poses":
    build_poses()
elif STATE == "animate":
    finish()
else:
    raise ValueError(STATE)
