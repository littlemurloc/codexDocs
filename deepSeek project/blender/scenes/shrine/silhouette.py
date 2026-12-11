"""二维剪影摆位（silhouette blocking）：先把「画面里占哪块」钉死，再三维化。

思路：
    对每个元素给定归一化矩形 (u0,v0,u1,v1) 与深度 d，
    求出能精确投影到该矩形的平面卡片位置与尺寸，平放于相机前方。
    这样构图必然与测量表一致，剩下要判断的是「遮挡关系」和「三维化是否保持轮廓」。

用法：
    tools\\blender.cmd -b --factory-startup --python scenes\\shrine\\silhouette.py
    tools\\blender.cmd -b scenes\\shrine\\silhouette.blend --python scenes\\temple\\render.py -- \
        --out <abs path> --res 640x360 --samples 16

布局（相机）来自 layout.json，卡片表在本文件 CARDS。
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame as F  # noqa: E402

BLEND = os.path.join(HERE, "silhouette.blend")

# (名称, u0, v0, u1, v1, 深度 m, 灰度, 厚度 m)
CARDS = [
    # 背景：右侧暗龛（放在最远，先画）
    ("aisle_dark",      0.655, 0.28, 1.000, 0.86, 26.0, 0.05, 0.2),
    # 立面（两层神殿）
    ("aedicula_body",   0.100, 0.315, 0.420, 0.630, 17.0, 0.85, 0.4),
    ("aedicula_pedmt",  0.135, 0.255, 0.375, 0.320, 17.0, 0.95, 0.4),
    ("niche_left",      0.150, 0.430, 0.215, 0.600, 16.4, 0.12, 0.2),
    ("niche_right",     0.230, 0.445, 0.295, 0.600, 16.4, 0.20, 0.2),
    ("platform",        0.040, 0.600, 0.430, 0.665, 15.0, 0.78, 0.6),
    # 台阶与碎石（前景）
    ("stairs",          0.275, 0.560, 0.410, 0.690, 9.5, 0.70, 0.4),
    ("rubble",          0.215, 0.610, 0.530, 0.980, 8.0, 0.45, 0.8),
    # 拱廊：中间小柱、转角大柱、两段拱
    ("col_mid",         0.440, 0.395, 0.500, 1.000, 12.0, 0.92, 0.4),
    ("col_corner",      0.600, 0.330, 0.672, 1.000, 9.0, 0.88, 0.4),
    ("arch_left",       0.420, 0.175, 0.560, 0.400, 12.0, 0.62, 0.3),
    ("arch_big",        0.660, 0.095, 1.000, 0.420, 9.0, 0.68, 0.3),
    # 左缘近景巨柱
    ("fg_column",       0.000, 0.120, 0.098, 1.000, 3.2, 0.55, 0.4),
]


def tan_half(lens, sensor=36.0):
    return (sensor / 2.0) / lens


def cam_basis(loc, target):
    loc = Vector(loc)
    fwd = (Vector(target) - loc).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0)))
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    right.normalize()
    up = right.cross(fwd).normalized()
    return loc, fwd, right, up


def card_transform(cam, lens, aspect, u0, v0, u1, v1, depth):
    """返回卡片中心与尺寸（世界单位），使其精确投影到给定归一化矩形。"""
    loc, fwd, right, up = cam_basis(cam["loc"], cam["target"])
    th = tan_half(lens)
    tv = th / aspect
    center_u = (u0 + u1) / 2.0
    center_v = (v0 + v1) / 2.0
    # 画面上的 1.0 宽度在深度 d 处对应的世界长度
    world_w = 2.0 * depth * th
    world_h = 2.0 * depth * tv
    offset_right = (center_u - 0.5) * world_w
    offset_up = (0.5 - center_v) * world_h
    center = loc + fwd * depth + right * offset_right + up * offset_up
    return center, ((u1 - u0) * world_w, (v1 - v0) * world_h), (fwd, right, up)


def flat_mat(name, value):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        if node.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(node)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (value, value, value, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def build_card(name, center, size, basis, thickness, mat):
    fwd, right, up = basis
    hw, hh = size[0] / 2.0, size[1] / 2.0
    ht = thickness / 2.0
    verts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                verts.append(center + right * (hw * sx) + up * (hh * sy) + fwd * (ht * sz))
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    # 索引顺序： (sx,sy,sz) -> 0..7
    idx = lambda a, b, c: a * 4 + b * 2 + c
    faces = [
        (idx(0, 0, 0), idx(0, 1, 0), idx(1, 1, 0), idx(1, 0, 0)),
        (idx(0, 0, 1), idx(1, 0, 1), idx(1, 1, 1), idx(0, 1, 1)),
        (idx(0, 0, 0), idx(1, 0, 0), idx(1, 0, 1), idx(0, 0, 1)),
        (idx(0, 1, 0), idx(0, 1, 1), idx(1, 1, 1), idx(1, 1, 0)),
        (idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)),
        (idx(1, 0, 0), idx(1, 1, 0), idx(1, 1, 1), idx(1, 0, 1)),
    ]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main() -> int:
    L = F.load()
    cam = L["camera"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    aspect = 16.0 / 9.0
    for name, u0, v0, u1, v1, depth, value, thickness in CARDS:
        center, size, basis = card_transform(cam, cam["lens"], aspect, u0, v0, u1, v1, depth)
        build_card(name, center, size, basis, thickness, flat_mat("M_" + name, value))

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    scene.world = world

    # 用 layout 里的相机参数建立真正的相机（与卡片使用同一套数学习惯）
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

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("SILHOUETTE_OK cards=%d" % len(CARDS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
