"""三维体量（massing）：把剪影卡片升级成真实三维形体，并保证前表面投影不变。

做法：对每个元素给定「归一化矩形 + 前表面深度 d + 向后延伸深度 span」，
    先用与相机内参的反算求出前表面中心与屏幕对应的世界尺寸，再按类型生成：
      - cylinder：柱子（竖直圆柱，直径 = 屏幕宽度世界尺寸）
      - box     ：立面/平台/暗龛（厚度 = span，沿相机前向）
      - slab    ：接近平面的构件（拱券、台阶等，厚度小）

验收方式：渲染后与 docs/reference_temple.png 叠加，逐构件核对落点。
用法：
    tools\\blender.cmd -b --factory-startup --python scenes\\shrine\\massing.py
    tools\\blender.cmd -b scenes\\shrine\\massing.blend --python scenes\\temple\\render.py -- \
        --out <abs> --res 640x360 --samples 24
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame as F  # noqa: E402

BLEND = os.path.join(HERE, "massing.blend")

# (名称, u0, v0, u1, v1, 前表面深度, 向后 span, 类型, 灰度)
PRIMS = [
    # 逐项取自 docs/METHOD_识图.md 第 3 节的测量表（±0.01）
    ("ceiling_band",    0.000, 0.000, 1.000, 0.120, 24.0, 1.0, "box",      0.12),
    ("wall_left_dark",  0.000, 0.090, 0.032, 1.000, 12.0, 1.0, "box",      0.14),
    ("aisle_back",      0.655, 0.240, 1.000, 0.900, 30.0, 1.0, "box",      0.10),
    # 左侧立面（两层）
    ("aedicula_body",   0.098, 0.300, 0.424, 0.640, 17.0, 4.0, "box",      0.80),
    ("aed_entab",       0.106, 0.286, 0.416, 0.306, 16.8, 0.8, "box",      0.90),
    ("aed_string",      0.106, 0.514, 0.416, 0.526, 16.6, 0.7, "box",      0.86),
    ("aed_pediment",    0.132, 0.228, 0.386, 0.284, 16.9, 0.9, "tri",      0.94),
    ("niche_left",      0.150, 0.404, 0.216, 0.600, 16.5, 1.4, "box",      0.14),
    ("niche_right",     0.230, 0.418, 0.296, 0.600, 16.5, 1.4, "box",      0.14),
    # 平台与台阶
    ("platform",        0.040, 0.596, 0.432, 0.670, 15.0, 6.0, "box",      0.70),
    ("platform_face",   0.040, 0.660, 0.432, 0.700, 14.8, 0.6, "box",      0.56),
    ("step_1",          0.278, 0.556, 0.408, 0.596, 9.6, 1.2, "box",       0.64),
    ("step_2",          0.278, 0.592, 0.386, 0.632, 9.4, 1.1, "box",       0.60),
    ("step_3",          0.278, 0.628, 0.364, 0.666, 9.2, 1.0, "box",       0.56),
    ("step_4",          0.278, 0.662, 0.342, 0.700, 9.0, 0.9, "box",       0.52),
    # 前景碎石（三块簇）与斜躺柱
    ("rubble_1",        0.222, 0.712, 0.396, 0.976, 8.2, 2.2, "box",       0.50),
    ("rubble_2",        0.300, 0.630, 0.530, 0.900, 8.0, 2.8, "box",       0.54),
    ("rubble_3",        0.245, 0.606, 0.360, 0.700, 7.8, 2.2, "box",       0.58),
    ("fallen_col",      0.300, 0.560, 0.505, 0.625, 8.6, 0.9, "box",       0.62),
    # 柱列与拱
    ("col_mid",         0.436, 0.380, 0.506, 1.000, 12.0, 0.0, "cylinder", 0.90),
    ("col_corner",      0.588, 0.316, 0.684, 1.000, 9.0, 0.0, "cylinder", 0.90),
    ("arch_left_span",  0.420, 0.170, 0.600, 0.290, 12.0, 0.5, "slab",     0.58),
    ("arch_big_span",   0.660, 0.020, 1.000, 0.150, 9.2, 0.6, "slab",      0.64),
    ("arch_big_impost", 0.660, 0.150, 0.706, 0.330, 9.0, 0.6, "box",       0.60),
    # 左缘近景巨柱
    ("fg_column",       0.000, 0.110, 0.104, 1.000, 3.2, 0.0, "cylinder",  0.56),
]


def flat_mat(name, value):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        if node.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(node)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (value, value, value, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def basis(cam):
    loc = Vector(cam["loc"])
    fwd = (Vector(cam["target"]) - loc).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0)))
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    right.normalize()
    up = right.cross(fwd).normalized()
    return loc, fwd, right, up


def frame_at(cam, lens, aspect, depth, u_c, v_c, span):
    """给定深度与屏幕中心，返回前表面中心、世界宽高、以及相机基向量。"""
    loc, fwd, right, up = basis(cam)
    th = (36.0 / 2.0) / lens
    tv = th / aspect
    world_w = 2.0 * depth * th
    world_h = 2.0 * depth * tv
    center = loc + fwd * depth + right * ((u_c - 0.5) * world_w) + up * ((0.5 - v_c) * world_h)
    center_back = center + fwd * (span / 2.0)
    return center_back, world_w, world_h, fwd, right, up


def add_box(name, center, size, fwd, right, up, mat):
    hw, hh, ht = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    bm = bmesh.new()
    vs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                vs.append(bm.verts.new(center + right * (hw * sx) + up * (hh * sy) + fwd * (ht * sz)))

    def idx(a, b, c):
        return a * 4 + b * 2 + c

    for f in [
        (idx(0, 0, 0), idx(0, 1, 0), idx(1, 1, 0), idx(1, 0, 0)),
        (idx(0, 0, 1), idx(1, 0, 1), idx(1, 1, 1), idx(0, 1, 1)),
        (idx(0, 0, 0), idx(1, 0, 0), idx(1, 0, 1), idx(0, 0, 1)),
        (idx(0, 1, 0), idx(0, 1, 1), idx(1, 1, 1), idx(1, 1, 0)),
        (idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)),
        (idx(1, 0, 0), idx(1, 1, 0), idx(1, 1, 1), idx(1, 0, 1)),
    ]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_cylinder(name, center, radius, height, fwd, right, up, mat, segments=28):
    bm = bmesh.new()
    ring_bot, ring_top = [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        off = right * (math.cos(a) * radius) + fwd * (math.sin(a) * radius)
        ring_bot.append(bm.verts.new(center + off - up * (height / 2.0)))
        ring_top.append(bm.verts.new(center + off + up * (height / 2.0)))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((ring_bot[i], ring_bot[j], ring_top[j], ring_top[i]))
    bm.faces.new(list(reversed(ring_bot)))
    bm.faces.new(ring_top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_tri(name, center, w, h, span, fwd, right, up, mat):
    """前表面为三角形的棱柱：底边在下、顶点在上、顶点居中。"""
    bm = bmesh.new()
    hw, hh = w / 2.0, h / 2.0
    tri = [(0.0, hh), (-hw, -hh), (hw, -hh)]
    front = [bm.verts.new(center + right * x + up * z - fwd * (span / 2.0)) for x, z in tri]
    back = [bm.verts.new(center + right * x + up * z + fwd * (span / 2.0)) for x, z in tri]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_arch_band(name, cam, lens, aspect, u_c, v_spring, du, dv, depth, mat, n=30, box_w=0.016):
    """沿半圆采样放置小方块，形成拱带剪影。"""
    for i in range(n + 1):
        t = math.pi * i / n
        u = u_c + math.cos(t) * du
        v = v_spring - math.sin(t) * dv
        w_world = box_w * 2.0 * depth * ((36.0 / 2.0) / lens)
        center, world_w, world_h, fwd, right, up = frame_at(cam, lens, aspect, depth, u, v, 0.30)
        add_box("%s_%02d" % (name, i), center, (w_world, w_world, 0.30), fwd, right, up, mat)




def add_arch_ribbon(name, cam, lens, aspect, u_c, v_spring, du, dv, depth, span, half_thick, mat, n=40):
    """连续拱肋：在相机平面内沿半圆取内外两条曲线，拉成带状并沿视线方向挤出。"""
    loc, fwd, right, up = basis(cam)
    th = (36.0 / 2.0) / lens
    tv = th / aspect
    world_w = 2.0 * depth * th
    world_h = 2.0 * depth * tv
    base = loc + fwd * depth

    def to_world(u, v):
        return (base + right * ((u - 0.5) * world_w) + up * ((0.5 - v) * world_h))

    bm = bmesh.new()
    outer, inner = [], []
    for i in range(n + 1):
        t = math.pi * i / n
        uo, vo = u_c + math.cos(t) * (du + half_thick), v_spring - math.sin(t) * (dv + half_thick)
        ui, vi = u_c + math.cos(t) * (du - half_thick), v_spring - math.sin(t) * (dv - half_thick)
        fo = to_world(uo, vo)
        fi = to_world(ui, vi)
        outer.append((bm.verts.new(fo - fwd * (span / 2.0)), bm.verts.new(fo + fwd * (span / 2.0))))
        inner.append((bm.verts.new(fi - fwd * (span / 2.0)), bm.verts.new(fi + fwd * (span / 2.0))))
    for i in range(n):
        of0, of1 = outer[i]
        of0n, of1n = outer[i + 1]
        if0, if1 = inner[i]
        if0n, if1n = inner[i + 1]
        bm.faces.new((of0, of0n, of1n, of1))     # 外弧面
        bm.faces.new((if0, if1, if1n, if0n))     # 内弧面
        bm.faces.new((of0, if0, if0n, of0n))     # 正面
        bm.faces.new((of1, of1n, if1n, if1))     # 背面
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob




def add_world_box(name, center, size_xyz, mat):
    """世界轴对齐的方块（size_xyz = (dx, dy, dz)）。"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size_xyz), verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_world_tri(name, center, w, h, span, mat):
    """世界对齐的山花棱柱：断面在 YZ 平面（底边在下、顶点在上），沿 X 挤出。"""
    bm = bmesh.new()
    hw, hh = w / 2.0, h / 2.0
    prof = [(0.0, hh), (-hw, -hh), (hw, -hh)]
    front = [bm.verts.new((-span / 2.0, y, z)) for y, z in prof]
    back = [bm.verts.new((span / 2.0, y, z)) for y, z in prof]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main() -> int:
    L = F.load()
    cam = L["camera"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    aspect = 16.0 / 9.0

    for name, u0, v0, u1, v1, depth, span, kind, value in PRIMS:
        u_c, v_c = (u0 + u1) / 2.0, (v0 + v1) / 2.0
        center, world_w, world_h, fwd, right, up = frame_at(cam, cam["lens"], aspect, depth, u_c, v_c, span)
        w = (u1 - u0) * world_w
        h = (v1 - v0) * world_h
        mat = flat_mat("M_" + name, value)
        if kind == "cylinder":
            add_cylinder(name, center, w / 2.0, h, fwd, right, up, mat)
            bh, ch = h * 0.030, h * 0.026
            base_z = center.z - h / 2.0
            top_z = center.z + h / 2.0
            add_world_box(name + "_plinth", (center.x, center.y, base_z + bh * 0.5),
                          (w * 1.1, w * 1.75, bh), mat)
            add_world_box(name + "_torus", (center.x, center.y, base_z + bh * 1.5),
                          (w * 0.95, w * 1.35, bh * 0.8), mat)
            add_world_box(name + "_echinus", (center.x, center.y, top_z - ch * 1.9),
                          (w * 0.9, w * 1.30, ch), mat)
            add_world_box(name + "_abacus", (center.x, center.y, top_z - ch * 0.5),
                          (w * 1.05, w * 1.95, ch * 1.4), mat)
        elif kind == "tri":
            add_world_tri(name, center + Vector((span / 2.0, 0.0, 0.0)), w, h, span, mat)
        else:
            depth_span = span if kind in ("box", "slab") else 0.2
            add_world_box(name, center + Vector((depth_span / 2.0, 0.0, 0.0)),
                          (depth_span, w, h), mat)

    # 拱肋：右巨拱 + 左段拱（连续带状）
    arch_mat = flat_mat("M_ArchBand", 0.72)
    add_arch_ribbon("arch_right_ribbon", cam, cam["lens"], aspect, 0.832, 0.372, 0.172, 0.286,
                    9.05, 0.70, 0.016, arch_mat)
    add_arch_ribbon("arch_left_ribbon", cam, cam["lens"], aspect, 0.508, 0.378, 0.092, 0.202,
                    12.0, 0.55, 0.013, arch_mat)

    # 地面（提供一个接触面，便于判断体量落地）
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60.0)
    me = bpy.data.meshes.new("Ground")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(flat_mat("M_Ground", 0.35))
    ground = bpy.data.objects.new("Ground", me)
    scene.collection.objects.link(ground)
    ground.location = (0.0, 0.0, 0.0)

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 5.0
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52.0), 0.0, math.radians(25.0))

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.10, 0.10, 0.13, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    scene.world = world

    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = cam["lens"]
    cam_obj = bpy.data.objects.new("CAM_Main", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = cam["loc"]
    tgt = bpy.data.objects.new("CAM_Target", None)
    scene.collection.objects.link(tgt)
    tgt.location = cam["target"]
    con = cam_obj.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    scene.camera = cam_obj

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.view_settings.view_transform = "Standard"

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("MASSING_OK prims=%d" % len(PRIMS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
