"""神殿白模 v3：修正朝向定义。

关键修正（相对 v2）：
- 立面（aedicula）局部坐标系改为「正面朝 -X」，宽度沿局部 Y —— v2 把龛开在 -Y 侧，
  旋转后就背对相机了
- 山花改为三角棱柱，不再是方块
- 拱廊柱列的 near 柱更靠近相机，右侧拱会自然被画框裁切（对应参考图的巨型近拱）

几何全部由 layout.json 驱动。
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame as F  # noqa: E402

BLEND = os.path.join(HERE, "blockout.blend")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    return bpy.context.scene


def mat_gray(name, value, rough=0.85):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (value, value, value, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def add_mesh(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, center, size, mat, yaw=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = add_mesh(name, bm, mat)
    ob.location = center
    ob.rotation_euler = Euler((0.0, 0.0, yaw))
    return ob


def cyl(name, center, radius, depth, mat, yaw=0.0, segments=20, rot_x=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    ob = add_mesh(name, bm, mat)
    ob.location = center
    ob.rotation_euler = Euler((rot_x, 0.0, yaw))
    return ob


def arch_band(name, center, radius, thickness, half_depth, mat, yaw, axis="x"):
    """半圆拱带。axis='x' 表示拱跨沿局部 X、断面在 XZ、沿 Y 挤出。"""
    bm = bmesh.new()
    seg = 16
    outer = [(math.cos(math.pi * i / seg) * radius, math.sin(math.pi * i / seg) * radius)
             for i in range(seg + 1)]
    inner = [(math.cos(math.pi * i / seg) * (radius - thickness),
              math.sin(math.pi * i / seg) * (radius - thickness)) for i in range(seg, -1, -1)]
    loop = outer + inner
    if axis == "x":
        front = [bm.verts.new((x, -half_depth, z)) for x, z in loop]
        back = [bm.verts.new((x, half_depth, z)) for x, z in loop]
    else:  # 拱跨沿局部 Y（用于立面开龛）
        front = [bm.verts.new((-half_depth, x, z)) for x, z in loop]
        back = [bm.verts.new((half_depth, x, z)) for x, z in loop]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(loop)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = add_mesh(name, bm, mat)
    ob.location = center
    ob.rotation_euler = Euler((0.0, 0.0, yaw))
    return ob


def prism(name, center, half_span_x, half_span_z, depth, mat, yaw):
    """三角棱柱（山花）。断面在 XZ：底边 -hsx..+hsx，顶点在 z=+2*hsz。"""
    bm = bmesh.new()
    pts = [(-half_span_x, 0.0), (half_span_x, 0.0), (0.0, half_span_z * 2.0)]
    front = [bm.verts.new((x, -depth / 2.0, z - half_span_z)) for x, z in pts]
    back = [bm.verts.new((x, depth / 2.0, z - half_span_z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = add_mesh(name, bm, mat)
    ob.location = center
    ob.rotation_euler = Euler((0.0, 0.0, yaw))
    return ob


def build_aedicula(L, m_stone, m_dark):
    a = L["aedicula"]
    yaw = math.radians(a["yaw"])
    w, d = a["width"], a["depth"]
    pz, ez0, ez1 = a["platform_z"], a["entab_z"][0], a["entab_z"][1]

    def W(lx, ly, lz):
        return F.local_to_world(a, lx, ly, lz)

    # 局部：X = 进深（正面在 -X），Y = 宽度
    box("AedPlatform", W(0.0, 0.0, pz / 2.0), (d + 2.4, w + 2.6, pz), m_stone, yaw)
    body_h = ez0 - pz
    box("AedBody", W(0.0, 0.0, pz + body_h / 2.0), (d, w, body_h), m_stone, yaw)

    for i, off in enumerate(a["niche_off"]):
        nw, nh = a["niche_w"], a["niche_h"]
        # 龛腔：贴在正面内侧
        box("AedNiche_%d" % i, W(-d / 2.0 + 0.30, off, pz + nh / 2.0), (0.6, nw, nh), m_dark, yaw)
        arch_band("AedNicheArch_%d" % i, W(-d / 2.0 + 0.06, off, pz + nh - nw / 2.0),
                  nw / 2.0 + 0.16, 0.30, 0.14, m_stone, yaw, axis="y")

    for i, off in enumerate((-w / 2 + 0.30, 0.0, w / 2 - 0.30)):
        box("AedPilaster_%d" % i, W(-d / 2.0 - 0.16, off, pz + body_h / 2.0),
            (0.36, 0.56, body_h), m_stone, yaw)

    box("AedEntab", W(0.0, 0.0, (ez0 + ez1) / 2.0), (d + 0.5, w + 0.6, ez1 - ez0), m_stone, yaw)
    box("AedDentil", W(-d / 2.0 - 0.30, 0.0, ez0 + 0.15), (0.24, w + 0.4, 0.18), m_stone, yaw)
    # 山花：三角棱柱，跨度沿局部 Y
    tri = prism("AedPediment", W(0.0, 0.0, (ez1 + a["pediment_top"]) / 2.0),
                (w + 1.0) / 2.0, (a["pediment_top"] - ez1) / 2.0, d + 0.8, m_stone, yaw)
    tri.rotation_euler = Euler((0.0, 0.0, yaw + math.radians(90.0)))

    for i in range(5):
        box("AedStep_%d" % i, W(-d / 2.0 - 0.9 - i * 0.34, 0.0, 0.12 + i * 0.28),
            (0.36, (w + 1.4) * (1.0 - i * 0.12), 0.28), m_stone, yaw)


def build_arcade(L, m_stone, m_dark, key="arcade", spans=(-1, 0, 1, 2), arches=(-0.5, 0.5, 1.5),
                 aisle=False):
    ar = L[key]
    yaw = math.radians(ar["yaw"])
    bay, spring, r = ar["bay"], ar["spring"], ar["col_r"]

    def W(lx, ly, lz):
        return F.local_to_world(ar, lx, ly, lz)

    for i, mult in enumerate(spans):
        x = mult * bay
        cyl("%s_Col_%d" % (key, i), W(x, 0.0, spring / 2.0 + 0.3), r, spring + 0.6, m_stone, yaw)
        box("%s_Base_%d" % (key, i), W(x, 0.0, 0.22), (r * 2.8, r * 2.8, 0.44), m_stone, yaw)
        box("%s_Cap_%d" % (key, i), W(x, 0.0, spring + 0.22), (r * 2.6, r * 2.6, 0.44), m_stone, yaw)

    for i, mult in enumerate(arches):
        arch_band("%s_Arch_%d" % (key, i), W(mult * bay, 0.0, spring), bay / 2.0 + 0.06, 0.40, 0.28,
                  m_stone, yaw)

    if aisle:
        box("%s_AisleWall" % key, W(bay * 1.0, -3.8, 5.4), (bay * 6.0, 0.5, 10.8), m_dark, yaw)
        box("%s_AisleFloor" % key, W(bay * 1.0, -2.0, 0.02), (bay * 6.0, 3.4, 0.1), m_dark, yaw)


def build_fg_column(L, m_stone):
    fg = L["fg_column"]
    x, y, _ = fg["loc"]
    cyl("FgColumn", (x, y, fg["h"] / 2.0), fg["r"], fg["h"], m_stone)
    box("FgBase", (x, y, 0.30), (fg["r"] * 3.0, fg["r"] * 3.0, 0.60), m_stone)
    box("FgCap", (x, y, fg["h"] - 0.35), (fg["r"] * 2.8, fg["r"] * 2.8, 0.70), m_stone)


def build_rubble(L, m_stone):
    rb = L["rubble"]
    rnd = random.Random(11)
    for i in range(9):
        ang = rnd.uniform(0, math.tau)
        rad = rnd.uniform(0.0, rb["radius"])
        s = rnd.uniform(0.35, 0.95)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            k = 1.0 + 0.26 * math.sin(v.co.x * 5.3 + i) * math.cos(v.co.y * 4.1 - i)
            v.co *= k
            v.co.x *= s * 1.3
            v.co.y *= s
            v.co.z *= s * 0.65
        ob = add_mesh("Rock_%d" % i, bm, m_stone)
        ob.location = (rb["loc"][0] + math.cos(ang) * rad,
                       rb["loc"][1] + math.sin(ang) * rad,
                       s * 0.45)
    box("FallenColumn", (rb["loc"][0] - 0.4, rb["loc"][1] + 0.2, 1.15), (3.4, 0.6, 0.6), m_stone,
        yaw=math.radians(-18.0))


def setup_render(scene, L):
    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = L["camera"]["lens"]
    cam = bpy.data.objects.new("CAM_Main", cam_data)
    scene.collection.objects.link(cam)
    cam.location = L["camera"]["loc"]
    tgt = bpy.data.objects.new("CAM_Target", None)
    scene.collection.objects.link(tgt)
    tgt.location = L["camera"]["target"]
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    scene.camera = cam

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 6.5
    sun_data.angle = 0.9
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Euler((math.radians(52.0), 0.0, math.radians(20.0)))

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.34, 0.34, 0.39, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.3
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.view_settings.view_transform = "Standard"


def main() -> int:
    L = F.load()
    scene = reset()
    m_stone = mat_gray("M_Stone", 0.58)
    m_dark = mat_gray("M_Dark", 0.18)

    box("Ground", (10.0, 0.0, -0.05), (70.0, 50.0, 0.1), mat_gray("M_Ground", 0.45))
    build_aedicula(L, m_stone, m_dark)
    # 转角结构：A 段沿视线后退，B 段从转角柱横跨画面右侧
    build_arcade(L, m_stone, m_dark, key="arcade", spans=(-1, 0, 1, 2), arches=(-0.5, 0.5, 1.5),
                 aisle=True)
    build_arcade(L, m_stone, m_dark, key="arcade_b", spans=(0, 1, 2), arches=(0.5, 1.5), aisle=False)
    build_fg_column(L, m_stone)
    build_rubble(L, m_stone)
    setup_render(scene, L)

    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("BLOCKOUT_OK objects=%d" % len(bpy.data.objects))
    return 0


if __name__ == "__main__":
    sys.exit(main())
